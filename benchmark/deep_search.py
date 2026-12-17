"""Look hard for an input on which a changed program differs from the original.

Runs both versions inside one process on thousands of random and edge inputs. Used only to
measure Plain Check on the three examples, because it needs inputs written for each example.

    python deep_search.py EXAMPLE ORIGINAL.py CHANGED.py HOW_MANY SEED
"""
import contextlib
import io
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plain_check.effect import difference  # noqa: E402
from plain_check.runner import Outcome  # noqa: E402


def radiocarbon(r):
    f14c = r.choice([r.uniform(0, 1.3), 10 ** r.uniform(-5, 0), r.choice([0, 1, 0.5, 0.001, -0.1, 0.1])])
    error = r.choice([r.uniform(0, 0.05), 0.001, r.choice([0, -0.01])])
    args = [f"--f14c={f14c:.6g}", f"--error={error:.4g}"]
    if r.random() < 0.6:
        args.append(f"--modern-carbon={r.choice([r.uniform(0, 100), r.uniform(0, 20), r.choice([0, 100, 90, 99, 99.5, -1, 150])]):.4g}")
    if r.random() < 0.5:
        args.append(f"--year={r.choice([1950, r.randint(1950, 2026)])}")
    return args


def lab_solution(r):
    def amount(units):
        number = r.choice([10 ** r.uniform(-3, 3), r.choice([1, 2, 5, 10, 100, 0.001, 0.002, 0.5]), r.choice([0, -1])
                           if r.random() < 0.05 else r.randint(1, 1000)])
        return f"{number:.5g} {r.choice(units)}"
    conc, volume = amount(["M", "mM", "uM"]), amount(["L", "mL", "uL"])
    if r.random() < 0.5:
        return ["weigh", "--substance=" + r.choice(["NaCl", "KCl", "CaCl2", "glucose", "Tris", "KBr"]), "--conc=" + conc, "--volume=" + volume]
    stock = conc if r.random() < 0.1 else amount(["M", "mM", "M"])
    return ["dilute", "--stock=" + stock, "--conc=" + conc, "--volume=" + volume]


def two_groups(r):
    spread = 10 ** r.uniform(-2, 2)
    a = [round(r.gauss(0, spread), 3) for _ in range(r.choice([2, 3, 5, 10, 30]))]
    b = [round(r.gauss(r.uniform(-2, 2) * spread, spread * r.choice([1, 1, 3, 0.2])), 3) for _ in range(r.choice([2, 3, 5, 10, 30]))]
    case = r.random()
    if case < 0.05:
        b = [round(x + 1, 3) for x in a]        # equal spread
    elif case < 0.08:
        b = list(a)                             # equal groups
    elif case < 0.10:
        a, b = [1.0] * len(a), [r.choice([1.0, 2.0])] * len(b)
    elif case < 0.12:
        a = a[:1]
    elif case < 0.16:
        b = [x * 1000 for x in b]
    elif case < 0.20:                           # very far apart
        b = [x + 500 * spread for x in b]
    elif case < 0.24:                           # pooled deviation 1, so that d can be exactly 0.2, 0.5 or 0.8
        step = r.choice([0.2, 0.5, 0.8])
        a, b = [1 + step, 2 + step, 3 + step], [1, 2, 3]
    return ["--a=" + ",".join(f"{x:.6g}" for x in a), "--b=" + ",".join(f"{x:.6g}" for x in b)]


def load(path):
    scope = {"__name__": "checked_program"}
    exec(compile(Path(path).read_text(encoding="utf-8"), path, "exec"), scope)
    return scope["main"]


def run(main, args):
    out = io.StringIO()
    sys.argv = ["program"] + args
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            main()
    except SystemExit:
        return Outcome("refused")
    except Exception as problem:  # any crash of the checked program is a result here
        return Outcome("crashed", type(problem).__name__)
    return Outcome("answered", out.getvalue())


if __name__ == "__main__":
    example, original, changed, how_many, seed = sys.argv[1:]
    source, best, hits = random.Random(int(seed)), None, 0
    first, second = load(original), load(changed)
    for _ in range(int(how_many)):
        args = globals()[example](source)
        found = difference(run(first, args), run(second, args))
        if found:
            hits += 1
            if best is None or found[0] > best["size"]:
                best = {"size": found[0] if math.isfinite(found[0]) else 1e9, "words": found[1], "inputs": args}
    print(json.dumps({"tried": int(how_many), "different": hits, "clearest": best}))
