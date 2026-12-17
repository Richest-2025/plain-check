"""Measure Plain Check on the three examples. Writes raw counts to benchmark/results/.

    python benchmark/measure.py            (about 15 minutes)
"""
import json
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from harmless import list_harmless  # noqa: E402
from plain_check.check import run_all  # noqa: E402
from plain_check.changes import list_changes  # noqa: E402
from plain_check.runner import answer_all, run_tests, temporary_copy  # noqa: E402
from plain_check.sources import facts_that_differ  # noqa: E402
from plain_check.table import read_project  # noqa: E402

EXAMPLES = ["radiocarbon", "lab_solution", "two_groups"]
SEEDS = [1, 2, 3, 4, 5]
DEEP = 10000
WORKERS = 4


def deep_search(example, original, code):
    """None if 10,000 inputs show no difference, otherwise the clearest difference."""
    with tempfile.TemporaryDirectory(prefix="plain_check_") as place:
        paths = [Path(place) / "original.py", Path(place) / "changed.py"]
        for path, text in zip(paths, (original, code)):
            path.write_text(text, encoding="utf-8", newline="")
        try:
            done = subprocess.run([sys.executable, "-B", str(HERE / "deep_search.py"), example, *map(str, paths), str(DEEP), "7"],
                                  capture_output=True, text=True, encoding="utf-8", timeout=300)
        except subprocess.TimeoutExpired:
            return {"tried": 0, "different": -1, "clearest": {"size": 1e9, "words": "the changed program never finishes", "inputs": []}}
    if done.returncode:
        raise RuntimeError(done.stderr)
    return json.loads(done.stdout)


def planted(example, project, codes, pool):
    original, runs, cache = codes[project.files[0]], [], {}
    for seed in SEEDS:
        result = run_all(project, seed=seed, most=0, workers=WORKERS)
        code_of = {(c.site, c.after): c.code for c in list_changes(codes, seed)}
        tried = result["errors"]["tried"]
        unseen = {code_of[t["site"], t["after"]] for t in tried if not t["by_table"]} - set(cache)
        cache.update(zip(unseen, pool.map(lambda c: deep_search(example, original, c), unseen)))
        for t in tried:
            t["deep"] = None if t["by_table"] else cache[code_of[t["site"], t["after"]]]
        runs.append({"seed": seed, "tried": tried, "answers_right": [a["right"] for a in result["answers"]],
                     "undeclared": result["sources"]["undeclared"], "untouched": result["original_untouched"]})
        print(example, "seed", seed, "planted", len(tried), flush=True)
    return runs


def try_code(project, file, code, rows):
    with temporary_copy(project.folder, {file: code}) as copy:
        return {"answers_wrong": sum(not v.right for v in answer_all(project, copy, rows)),
                "tests_fail": not run_tests(project, copy)}


def fewer_answers(runs, how_many):
    """Share of all planted errors noticed with only k known answers (average of up to 200 choices)."""
    changes = [set(t["answers_that_noticed"]) for run in runs for t in run["tried"]]
    shares = []
    for k in range(1, how_many + 1):
        choices = list(combinations(range(how_many), k))
        if len(choices) > 200:
            choices = random.Random(1).sample(choices, 200)
        noticed = sum(bool(c & set(chosen)) for chosen in choices for c in changes)
        shares.append(round(noticed / (len(choices) * len(changes)), 4))
    return shares


def main():
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    beliefs = json.loads((HERE / "misunderstandings.json").read_text(encoding="utf-8"))["items"]
    with ThreadPoolExecutor(WORKERS) as pool:
        for example in EXAMPLES:
            project = read_project(HERE.parent / "examples" / example)
            file, rows = project.files[0], project.of_kind("answer")
            codes = {file: (project.folder / file).read_text(encoding="utf-8")}
            runs = planted(example, project, codes, pool)

            harmless = list_harmless(codes[file])
            checks = pool.map(lambda h: try_code(project, file, h["code"], rows), harmless)
            searches = pool.map(lambda h: deep_search(example, codes[file], h["code"]), harmless)
            harmless = [{"line": h["line"], "words": h["words"], **c, "deep": s} for h, c, s in zip(harmless, checks, searches)]

            wrong = []
            for item in (b for b in beliefs if b["example"] == example):
                code = codes[file].replace(item["old"], item["new"])
                facts = sorted(facts_that_differ(project, {file: code}))
                wrong.append({"belief": item["belief"], **try_code(project, file, code, rows), "facts_that_differ": facts})

            data = {"example": example, "seeds": SEEDS, "known_answers": len(rows), "inputs_per_deep_search": DEEP, "runs": runs,
                    "harmless": harmless, "misunderstandings": wrong, "fewer_answers": fewer_answers(runs, len(rows))}
            (out / f"{example}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    print("done")


if __name__ == "__main__":
    main()
