"""Does a planted error matter? Try other inputs and compare the two programs."""
import ast
import random
import re

from . import units
from .runner import NUMBER, Outcome, command, run
from .table import to_number


def word_groups(codes):
    """Words that the code lists together, such as {"NaCl": ..., "KCl": ...}: one can replace another."""
    groups = []
    for code in codes.values():
        for node in ast.walk(ast.parse(code)):
            parts = node.keys if isinstance(node, ast.Dict) else getattr(node, "elts", [])
            words = [p.value for p in parts if isinstance(p, ast.Constant) and isinstance(p.value, str)]
            if len(words) > 1:
                groups.append(words)
    return groups


def other_inputs(rows, limits, groups=(), seed=1, most=80):
    """New inputs made from the known answers: one value at a time is changed."""
    tried, result = set(), []

    def keep(inputs):
        key = tuple(inputs.items())
        if key not in tried:
            tried.add(key)
            result.append(inputs)

    for row in rows:
        keep(dict(row.inputs))
    known = len(result)
    for row in rows:
        for name, text in row.inputs.items():
            for new in _other_words(text, groups):
                keep({**row.inputs, name: new})
    worded = len(result)
    for row in rows:
        for name, text in row.inputs.items():
            for new in _other_numbers(text, limits):
                keep({**row.inputs, name: new})
    numbers = result[worded:]
    random.Random(seed).shuffle(numbers)
    return (result[:worded] + numbers)[:max(most, known)]


def _other_words(text, groups):
    """'NaCl' -> 'KCl', or '250 mL' -> '250 uL', if the code lists these words together."""
    head, gap, last = text.rpartition(" ")
    return [head + gap + word for group in groups if last in group for word in group if word != last]


def _other_numbers(text, limits):
    """Other values for a number, a number with a unit, or a list of numbers."""
    match = re.fullmatch(r"(\S+)(\s*\S*)", text)
    number = to_number(match.group(1)) if match else None
    if number is not None:
        values = [number * f for f in (0.001, 0.1, 0.5, 0.9, 1.1, 2, 10, 1000)] + [-number] + list(limits)
        return [f"{value:.6g}{match.group(2)}" for value in values]
    parts = [to_number(p) for p in text.split(",")]
    if len(parts) > 1 and None not in parts:
        lists = [parts[:-1], parts[:2], [p * 10 for p in parts], [p + 1 for p in parts],
                 [p - parts[0] for p in parts], parts[:-1] + [parts[-1] * 3], [parts[0]] * len(parts)]
        return [",".join(f"{p:.6g}" for p in numbers) for numbers in lists]
    return []


def difference(before, after):
    """(size, words) of the difference between two runs; None if nothing that a user sees differs."""
    if before.how != after.how:
        names = {"answered": "gives an answer", "refused": "refuses", "crashed": "crashes", "too slow": "never finishes"}
        return 1e9, f"the program {names[before.how]}; with the change it {names[after.how]}"
    if before.how != "answered" or before.text == after.text:
        return None
    old, new = before.text.splitlines(), after.text.splitlines()
    best = None
    for a, b in zip(old, new):
        if a == b:
            continue
        x, y = NUMBER.findall(a), NUMBER.findall(b)
        size = 1e8  # other words
        if len(x) == len(y) == 1 and (pair := _same_kind(a, b)):
            size = abs(pair[1] - pair[0]) / max(abs(pair[0]), 1e-12)
        if best is None or size > best[0]:
            best = (size, f"'{a.strip()}' becomes '{b.strip()}'")
    for line in (line for line in old + new if (line in old) != (line in new)):
        if len(old) != len(new):
            return 1e8, f"the line '{line.strip()}' {'disappears' if line in old else 'appears'}"
    return best


def _same_kind(a, b):
    """The two numbers of two printed lines, in one unit, if the lines differ in nothing else."""
    (p, q), (first, second) = (NUMBER.search(a), NUMBER.search(b)), (a, b)
    numbers = [float(m.group().replace(",", "")) for m in (p, q)]
    if first[:p.start()] != second[:q.start()]:
        return None
    rest = [first[p.end():].strip(), second[q.end():].strip()]
    if rest[0] == rest[1]:
        return numbers
    scale = units.factor(rest[1], rest[0])
    return None if scale is None else [numbers[0], numbers[1] * scale]


def look_for_effect(project, folder, inputs, normal):
    """Run the changed copy on the other inputs and return the clearest difference found.

    `normal` maps the position of each input set to what the original program does.
    """
    best = None
    for position, values in enumerate(inputs):
        before: Outcome = normal[position]
        after = run(command(project.run, values), folder, project.timeout)
        found = difference(before, after)
        if found and (best is None or found[0] > best["size"]):
            best = {"size": found[0], "words": found[1], "inputs": values}
            if found[0] > 0.01:
                break  # clearly visible, no need to look further
    return best
