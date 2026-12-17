"""Run the checked program in a temporary copy and compare what it prints."""
import hashlib
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from . import units
from .table import REFUSES

LEFT_OUT = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "venv", "node_modules", ".pytest_cache")
NUMBER = re.compile(r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)?\.?\d+(?:[eE][-+]?\d+)?|[-+]?\d+\.")


@dataclass(frozen=True)
class Outcome:
    """What happened in one run: 'answered', 'refused', 'crashed' or 'too slow'."""
    how: str
    text: str = ""


@dataclass(frozen=True)
class Verdict:
    right: bool
    got: str
    unit_seen: bool = True


def fingerprint(folder):
    """One hash for all files, to show that the original was not touched."""
    total = hashlib.sha256()
    for path in sorted(Path(folder).rglob("*")):
        if path.is_file() and ".git" not in path.parts and "__pycache__" not in path.parts:
            total.update(str(path.relative_to(folder)).encode() + b"\0" + path.read_bytes() + b"\0")
    return total.hexdigest()


@contextmanager
def temporary_copy(folder, replace=None):
    """A copy of the project; `replace` maps a file name to new text for that file."""
    with tempfile.TemporaryDirectory(prefix="plain_check_", ignore_cleanup_errors=True) as place:
        copy = Path(place) / "project"
        shutil.copytree(folder, copy, ignore=LEFT_OUT)
        for name, text in (replace or {}).items():
            (copy / name).write_text(text, encoding="utf-8", newline="")
        yield copy


def run(words, folder, timeout):
    """Run one command without a shell. 'python' means the Python that runs Plain Check."""
    if words[0] in ("python", "python3"):
        words = [sys.executable] + words[1:]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONHASHSEED="0")
    try:
        done = subprocess.run(words, cwd=folder, env=env, timeout=timeout, capture_output=True,
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return Outcome("too slow")
    except OSError as problem:
        return Outcome("crashed", str(problem))
    if done.returncode == 0:
        return Outcome("answered", done.stdout)
    if "Traceback (most recent call last)" in done.stderr:
        return Outcome("crashed", done.stderr.strip().splitlines()[-1])
    return Outcome("refused", done.stderr.strip() or done.stdout.strip())


def command(template, inputs):
    """Fill the run line. {name} takes one input; {inputs} takes the rest as --name=value."""
    words, used = [], set()
    for word in shlex.split(template):
        for name in re.findall(r"\{(\w+)\}", word):
            if name != "inputs" and name in inputs:
                word = word.replace("{" + name + "}", inputs[name])
                used.add(name)
        words.append(word)
    rest = [f"--{n.replace('_', '-')}={v}" for n, v in inputs.items() if n not in used]
    return [w for word in words for w in (rest if word == "{inputs}" else [word])]


def printed_value(label, text):
    """The text after a label such as 'Radiocarbon age:'; None if it is not printed exactly once."""
    start = re.compile(re.escape(label.strip()) + r"\s*[:=]\s*(.*)", re.IGNORECASE)
    found = [m.group(1).strip() for line in text.splitlines() if (m := start.fullmatch(line.strip()))]
    return found[0] if len(found) == 1 else None


def compare(row, outcome):
    """Compare one known answer with one run."""
    if row.value == REFUSES:
        words = {"refused": "it refused", "answered": "it gave an answer"}
        return Verdict(outcome.how == "refused", words.get(outcome.how, f"the program {outcome.how}"))
    if outcome.how != "answered":
        return Verdict(False, f"the program {outcome.how}" + (f": {outcome.text}" if outcome.text else ""))
    printed = printed_value(row.output, outcome.text)
    if printed is None:
        return Verdict(False, f"no single line '{row.output}:' in the output")
    if row.number is None:
        return Verdict(printed.casefold().startswith(row.value.casefold()), printed)
    match = NUMBER.match(printed)
    if not match:
        return Verdict(False, printed)
    number = float(match.group().replace(",", ""))
    unit_seen = True
    if row.unit:
        after = printed[match.end():].strip()
        unit = after.split()[0].strip(",;()") if after else ""
        scale = units.factor(unit, row.unit) if unit else None
        if scale is not None:
            number *= scale
        elif unit and units.parse(unit):
            return Verdict(False, f"{printed} (the unit does not fit {row.unit})")
        else:
            unit_seen = False
    close = abs(number - row.number) <= row.allowed_difference() * (1 + 1e-9) + 1e-12 * abs(row.number)
    return Verdict(close, printed, unit_seen)


def answer_all(project, folder, rows):
    """Run every known answer; the same inputs are run only once."""
    seen, verdicts = {}, []
    for row in rows:
        words = command(project.run, row.inputs)
        key = tuple(words)
        if key not in seen:
            seen[key] = run(words, folder, project.timeout)
        verdicts.append(compare(row, seen[key]))
    return verdicts


def run_tests(project, folder):
    """True if the project's own tests pass."""
    return run(shlex.split(project.tests), folder, max(60.0, project.timeout)).how == "answered"
