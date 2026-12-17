"""Read the researcher's table (CSV) and the small settings file."""
import csv
import math
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

COLUMNS = ["kind", "id", "what", "inputs", "output", "value", "unit", "tolerance",
           "source", "opened_by", "opened_on", "note"]
KINDS = ("must", "fact", "answer", "expert")
REFUSES = "refuses"


class TableError(Exception):
    """A problem that the person who filled in the table can fix."""


@dataclass
class Row:
    line: int
    kind: str
    id: str
    what: str
    inputs: dict = field(default_factory=dict)
    output: str = ""
    value: str = ""
    unit: str = ""
    tolerance: str = ""
    source: str = ""
    opened_by: str = ""
    opened_on: str = ""
    note: str = ""

    @property
    def number(self):
        return to_number(self.value)

    def allowed_difference(self):
        """Tolerance as a plain number. Blank means: the rounding of the written value."""
        text = self.tolerance.replace("±", "").strip()
        if text.endswith("%"):
            return abs(self.number) * to_number(text[:-1]) / 100
        if text:
            return to_number(text)
        mantissa, _, exponent = self.value.lower().partition("e")
        decimals = len(mantissa.partition(".")[2])
        return 0.5 * 10 ** (int(exponent or 0) - decimals)


@dataclass
class Project:
    folder: Path
    name: str
    run: str
    tests: str
    files: list
    rows: list
    timeout: float = 10.0

    def of_kind(self, kind):
        return [row for row in self.rows if row.kind == kind]


def to_number(text):
    try:
        number = float(text)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def read_inputs(text, line):
    """'f14c=0.5; error=0.005' -> {'f14c': '0.5', 'error': '0.005'}"""
    inputs = {}
    for part in filter(None, (p.strip() for p in text.split(";"))):
        name, sign, value = part.partition("=")
        if not sign or not re.fullmatch(r"[A-Za-z][\w-]*", name.strip()):
            raise TableError(f"Line {line}: write inputs as name=value; name=value. This part is unclear: '{part}'")
        inputs[name.strip()] = value.strip()
    return inputs


def check_row(row):
    if row.kind not in KINDS:
        raise TableError(f"Line {row.line}: the first column must be one of {', '.join(KINDS)}, not '{row.kind}'")
    if not row.id:
        raise TableError(f"Line {row.line}: the id is empty")
    for name in ("value", "tolerance"):
        if re.fullmatch(r"[-+]?\d+,\d+%?", getattr(row, name)):
            raise TableError(f"Line {row.line}: write '{getattr(row, name)}' with a dot or without the comma, "
                             "so that it cannot be misread")
    if row.kind == "fact" and row.number is None:
        raise TableError(f"Line {row.line}: the value of a fact must be a number")
    if row.kind == "answer":
        if not row.value:
            raise TableError(f"Line {row.line}: a known answer needs a value (or the word '{REFUSES}')")
        if row.value != REFUSES and not row.output:
            raise TableError(f"Line {row.line}: say in 'output' which printed line holds the answer")
        bare = row.tolerance.replace("±", "").strip().rstrip("%")
        if bare and (to_number(bare) is None or to_number(bare) < 0):
            raise TableError(f"Line {row.line}: the tolerance must be a number or a percentage")


def read_table(path):
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise TableError(f"{Path(path).name}: save the table as 'CSV UTF-8'") from None
    first = text.split("\n", 1)[0]
    mark = max(",;\t", key=first.count)  # Excel uses ';' in many countries
    rows = []
    reader = csv.DictReader(text.splitlines(), delimiter=mark)
    missing = [c for c in COLUMNS[:6] if c not in (reader.fieldnames or [])]
    if missing:
        raise TableError(f"{Path(path).name}: these columns are missing: {', '.join(missing)}")
    for cells in reader:
        cells = {k: (v or "").strip() for k, v in cells.items() if k in COLUMNS}
        if not any(cells.values()):
            continue
        cells["kind"] = cells["kind"].lower()
        cells["inputs"] = read_inputs(cells["inputs"], reader.line_num)
        row = Row(line=reader.line_num, **cells)
        check_row(row)
        rows.append(row)
    return rows


def read_project(folder):
    folder = Path(folder).resolve()
    settings = folder / "plain_check.toml"
    if not settings.is_file():
        raise TableError("There is no plain_check.toml in this folder. "
                         "'python -m plain_check new FOLDER' makes one to fill in.")
    try:
        data = tomllib.loads(settings.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as problem:
        raise TableError(f"plain_check.toml cannot be read: {problem}") from None
    for name in ("run", "files"):
        if not data.get(name):
            raise TableError(f"plain_check.toml: '{name}' is missing")
    for name in data["files"]:
        path = (folder / name).resolve()
        if folder not in path.parents or not path.is_file():
            raise TableError(f"plain_check.toml: '{name}' is not a file in this folder")
    return Project(folder=folder, name=data.get("name", folder.name), run=data["run"],
                   tests=data.get("tests", ""), files=list(data["files"]),
                   rows=read_table(folder / data.get("table", "table.csv")),
                   timeout=float(data.get("timeout", 10)))
