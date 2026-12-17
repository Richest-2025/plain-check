"""Turn benchmark/results/*.json into the tables used in docs/RESULTS.md (Markdown on the screen)."""
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLES = ["radiocarbon", "lab_solution", "two_groups"]


def matters(item):
    """Real: a known answer noticed it, or the deep search found a result that differs by 1% or more.

    Below 1% there were only the same amount in another unit ('1.000 L' or '1000.00 mL') and the last digit."""
    return item["by_table"] or (item["deep"]["different"] != 0 and item["deep"]["clearest"]["size"] >= 0.01)


def row(cells):
    print("| " + " | ".join(str(c) for c in cells) + " |")


def head(cells):
    row(cells)
    row(["---"] + ["---:"] * (len(cells) - 1))


def counts(tried):
    real = [t for t in tried if matters(t)]
    table = [t["by_table"] or t["by_facts"] for t in real]
    return {"planted": len(tried), "no effect": len(tried) - len(real), "real": len(real),
            "tests": sum(t["by_tests"] for t in real), "answers": sum(t["by_table"] for t in real), "table": sum(table),
            "either": sum(a or t["by_tests"] for a, t in zip(table, real)),
            "tests only": sum(t["by_tests"] and not a for a, t in zip(table, real)),
            "table only": sum(a and not t["by_tests"] for a, t in zip(table, real)),
            "tests without effect": sum(t["by_tests"] for t in tried if not matters(t)),
            "facts without effect": sum(t["by_facts"] for t in tried if not matters(t))}


def main():
    data = {e: json.loads((HERE / "results" / f"{e}.json").read_text(encoding="utf-8")) for e in EXAMPLES}
    names = ["planted", "no effect", "real", "tests", "answers", "table", "either", "tests only", "table only",
             "tests without effect", "facts without effect"]

    print("\n### Every seed\n")
    head(["Example, seed"] + names)
    totals = defaultdict(int)
    for e in EXAMPLES:
        own = defaultdict(int)
        for run in data[e]["runs"]:
            c = counts(run["tried"])
            row([f"{e}, {run['seed']}"] + [c[n] for n in names])
            for n in names:
                own[n] += c[n]
                totals[n] += c[n]
        row([f"**{e}, all seeds**"] + [own[n] for n in names])
    row(["**All**"] + [totals[n] for n in names])

    print("\n### By kind of error (real ones, all seeds)\n")
    head(["Kind", "real", "tests", "answers", "table", "either"])
    for kind in ["sign", "times", "constant", "unit", "comparison", "limit", "swap"]:
        c = counts([t for e in EXAMPLES for r in data[e]["runs"] for t in r["tried"] if t["kind"] == kind])
        row([kind] + [c[n] for n in ("real", "tests", "answers", "table", "either")])

    print("\n### Inside main() and in the other functions (real ones, all seeds)\n")
    head(["Example", "real in main", "tests", "table", "real elsewhere", "tests", "table"])
    for e in EXAMPLES:
        every = [t for r in data[e]["runs"] for t in r["tried"]]
        a, b = counts([t for t in every if t["where"] == "main"]), counts([t for t in every if t["where"] != "main"])
        row([e] + [c[n] for c in (a, b) for n in ("real", "tests", "table")])

    print("\n### What the tool told the user about errors that its table did not notice (all seeds)\n")
    head(["Example", "effect of 1% or more shown", "of these real", "no effect or under 1%", "of these real"])
    for e in EXAMPLES:
        left = [t for r in data[e]["runs"] for t in r["tried"] if not t["by_table"] and not t["by_facts"]]
        shown = [t for t in left if t["effect"] and t["effect"]["size"] >= 0.01]
        hidden = [t for t in left if t not in shown]
        row([e, len(shown), sum(matters(t) for t in shown), len(hidden), sum(matters(t) for t in hidden)])

    print("\n### Harmless rewrites\n")
    head(["Example", "rewrites", "known answers failed", "own tests failed", "output differed by 1% or more in the deep search"])
    for e in EXAMPLES:
        h = data[e]["harmless"]
        row([e, len(h), sum(x["answers_wrong"] > 0 for x in h), sum(x["tests_fail"] for x in h), sum(x["deep"]["different"] != 0 and x["deep"]["clearest"]["size"] >= 0.01 for x in h)])

    print("\n### Misunderstandings\n")
    head(["Belief", "known answers wrong", "facts that differ", "own tests fail"])
    for e in EXAMPLES:
        for m in data[e]["misunderstandings"]:
            row([f"{e}: {m['belief']}", m["answers_wrong"], ", ".join(m["facts_that_differ"]) or 0, "yes" if m["tests_fail"] else "no"])

    print("\n### Share of all planted errors noticed with fewer known answers\n")
    for e in EXAMPLES:
        print(f"- {e}: " + ", ".join(f"{k}: {s:.0%}" for k, s in enumerate(data[e]["fewer_answers"], 1)))

    print("\n### Changes without a real effect, one line per place\n")
    for e in EXAMPLES:
        places = defaultdict(set)
        for r in data[e]["runs"]:
            for t in r["tried"]:
                if not matters(t):
                    places[t["line"], t["before"]].add(t["after"])
        for (line, before), after in sorted(places.items()):
            print(f"- {e} {line}: `{before}`")
            for text in sorted(after):
                print(f"    - `{text}`")


if __name__ == "__main__":
    main()
