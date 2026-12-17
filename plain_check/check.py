"""The three checks, put together into one result that can be saved as JSON."""
import datetime
import random
from concurrent.futures import ThreadPoolExecutor

from . import __version__
from .changes import KINDS, limits_in, list_changes
from .effect import look_for_effect, other_inputs, word_groups
from .runner import answer_all, command, fingerprint, run, run_tests, temporary_copy
from .sources import check_sources, facts_that_differ
from .table import TableError


def check_answers(project):
    """Known answers on the untouched program, run twice to notice programs that vary."""
    rows = project.of_kind("answer")
    with temporary_copy(project.folder) as copy:
        first = answer_all(project, copy, rows)
        second = answer_all(project, copy, rows)
    return [{"id": row.id, "what": row.what, "inputs": row.inputs, "output": row.output, "expected": row.value,
             "unit": row.unit, "tolerance": row.tolerance, "source": row.source, "opened_by": row.opened_by,
             "right": a.right, "got": a.got, "unit_seen": a.unit_seen, "steady": a == b}
            for row, a, b in zip(rows, first, second)]


def try_change(project, codes, change, rows, with_tests, probes, normal, look_at_all=False):
    """Plant one error in a fresh copy and see which checks notice it."""
    with temporary_copy(project.folder, {change.file: change.code}) as copy:
        verdicts = answer_all(project, copy, rows)
        by_table = [not v.right for v in verdicts]
        by_tests = (not run_tests(project, copy)) if with_tests else None
        effect = None
        if look_at_all or not any(by_table):
            effect = look_for_effect(project, copy, probes, normal)
    by_facts = bool(facts_that_differ(project, {change.file: change.code}) - facts_that_differ(project, codes))
    return {"file": change.file, "line": change.line, "kind": change.kind, "where": change.where,
            "words": change.words, "before": change.before, "after": change.after, "site": change.site,
            "by_table": any(by_table), "answers_that_noticed": [i for i, hit in enumerate(by_table) if hit],
            "by_facts": by_facts, "by_tests": by_tests, "effect": effect}


def plant_errors(project, codes, rows, seed, most, workers):
    """Plant up to `most` errors, one at a time. `rows` are the answers the original gets right."""
    with_tests = False
    if project.tests:
        with temporary_copy(project.folder) as copy:
            with_tests = run_tests(project, copy)
    changes = list_changes(codes, seed)
    possible = len(changes)
    if most and possible > most:
        keep = set(random.Random(seed).sample(range(possible), most))
        changes = [c for i, c in enumerate(changes) if i in keep]
    probes = other_inputs(project.of_kind("answer"), limits_in(codes), word_groups(codes), seed)
    with ThreadPoolExecutor(workers) as pool:
        with temporary_copy(project.folder) as copy:
            normal = list(pool.map(lambda v: run(command(project.run, v), copy, project.timeout), probes))
        tried = list(pool.map(lambda c: try_change(project, codes, c, rows, with_tests, probes, normal), changes))
    return {"tests_given": bool(project.tests), "tests_pass": with_tests, "possible": possible,
            "other_inputs": len(probes), "tried": tried}


def run_all(project, seed=1, most=80, workers=4):
    codes = {}
    for name in project.files:
        if not name.endswith(".py"):
            raise TableError(f"'{name}': planting errors works only in Python files for now")
        # newline="" keeps Windows line ends, so that only the planted error differs
        with open(project.folder / name, encoding="utf-8", newline="") as file:
            codes[name] = file.read()
    before = fingerprint(project.folder)
    answers = check_answers(project)
    good = [row for row, a in zip(project.of_kind("answer"), answers) if a["right"] and a["steady"]]
    return {
        "plain_check": __version__, "name": project.name, "date": datetime.date.today().isoformat(), "seed": seed,
        "files": project.files,
        "must": [{"id": r.id, "what": r.what} for r in project.of_kind("must")],
        "expert": [{"id": r.id, "what": r.what, "note": r.note} for r in project.of_kind("expert")],
        "answers": answers,
        "sources": check_sources(project, codes),
        "errors": plant_errors(project, codes, good, seed, most, workers),
        "kinds": KINDS,
        "original_untouched": fingerprint(project.folder) == before,
    }
