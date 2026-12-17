"""Planted errors: list small deliberate changes that can be made to Python code."""
import ast
import random
import re
from dataclasses import dataclass


KINDS = {
    "sign": "plus and minus swapped",
    "times": "multiply and divide swapped",
    "constant": "a number changed",
    "unit": "a conversion factor changed",
    "comparison": "a comparison turned around",
    "limit": "a limit moved",
    "swap": "two values swapped",
}
# Numbers that usually convert units, and what they are often confused with.
FACTORS = {
    1000: [1, 100, 1_000_000], 100: [1, 10, 1000], 60: [1, 24, 3600], 24: [1, 12, 60], 3600: [1, 60],
    1_000_000: [1, 1000], 1e-3: [1, 1e-2, 1e-6], 1e-6: [1, 1e-3, 1e-9], 1e-9: [1e-6], 1e-2: [1, 1e-3],
    365: [12, 360], 365.25: [12, 360], 7: [5, 30], 12: [10, 24],
}
OPERATORS = {ast.Add: ("+", "-"), ast.Sub: ("-", "+"), ast.Mult: ("*", "/"), ast.Div: ("/", "*")}
TURNED = {ast.Lt: ("<", ">"), ast.Gt: (">", "<"), ast.LtE: ("<=", ">="), ast.GtE: (">=", "<="),
          ast.Eq: ("==", "!="), ast.NotEq: ("!=", "=="), ast.In: ("in", "not in"), ast.NotIn: ("not in", "in")}
MOVED = {ast.Lt: ("<", "<="), ast.LtE: ("<=", "<"), ast.Gt: (">", ">="), ast.GtE: (">=", ">")}
SAME_EITHER_WAY = {"min", "max", "print", "isinstance", "hypot", "gcd", "isclose"}
NOT_CHANGED = {"exit", "_exit", "SystemExit"}  # exit codes are not facts


@dataclass(frozen=True)
class Change:
    file: str
    line: int
    kind: str
    where: str      # name of the function, or "the top of the file"
    words: str      # plain description
    before: str     # source line before and after
    after: str
    code: str       # the whole changed file
    site: str       # the same place and kind, whatever number was chosen


class _Text:
    """The code with byte positions, because that is how Python's parser counts."""

    def __init__(self, code):
        self.raw = code.encode("utf-8")
        self.starts = [0]
        for line in self.raw.splitlines(keepends=True):
            self.starts.append(self.starts[-1] + len(line))

    def span(self, node):
        return (self.starts[node.lineno - 1] + node.col_offset, self.starts[node.end_lineno - 1] + node.end_col_offset)

    def get(self, node):
        start, end = self.span(node)
        return self.raw[start:end].decode("utf-8")

    def between(self, left, right, symbol):
        """Position of an operator between two parts of an expression."""
        start, end = self.span(left)[1], self.span(right)[0]
        gap = re.sub(rb"#[^\n]*", lambda m: b" " * len(m.group()), self.raw[start:end])
        match = re.search(rb"\s+".join(re.escape(word).encode() for word in symbol.split()), gap)
        return (start + match.start(), start + match.end()) if match else None


def another_number(value, choice):
    """A wrong number of a believable kind: swapped digits, 1% or 10% off, or a slipped decimal point."""
    if isinstance(value, int) and abs(value) <= 2:
        return value + 1
    options = [value * 1.1, value * 0.9, value * 1.01, value * 0.99, value * 10, value / 10]
    digits = re.sub(r"[^\d]", "", repr(value)) if "e" not in repr(value) else ""
    text = repr(value)
    for i in range(len(text) - 1):
        a, b = text[i], text[i + 1]
        if digits and a.isdigit() and b.isdigit() and a != b and not (i == 0 and b == "0"):
            options.append(float(text[:i] + b + a + text[i + 2:]))
    new = choice.choice(options)
    if isinstance(value, int):
        new = round(new)
        return new if new != value else value + 1
    return float(f"{new:.6g}") if float(f"{new:.6g}") != value else value * 1.1


class _Finder(ast.NodeVisitor):
    def __init__(self, file, code, seed):
        self.file, self.code, self.seed = file, code, seed
        self.text, self.lines = _Text(code), code.splitlines()
        self.function, self.in_compare, self.found = "", False, []

    # --- making one change -------------------------------------------------
    def add(self, node, kind, span, new, words):
        if span is None:
            return
        raw = self.text.raw[:span[0]] + new.encode("utf-8") + self.text.raw[span[1]:]
        changed = raw.decode("utf-8")
        try:
            if ast.dump(ast.parse(changed)) == ast.dump(ast.parse(self.code)):
                return
        except SyntaxError:
            return
        line = self.text.raw[:span[0]].count(b"\n") + 1
        column = span[0] - self.text.starts[line - 1]
        self.found.append(Change(
            self.file, line, kind, self.function or "the top of the file", words,
            self.lines[line - 1].strip(), changed.splitlines()[line - 1].strip(), changed,
            f"{self.file}:{line}:{column}:{kind}"))

    def random_at(self, node):
        return random.Random(f"{self.seed}:{self.file}:{node.lineno}:{node.col_offset}")

    # --- walking through the code ------------------------------------------
    def visit_FunctionDef(self, node):
        outer, self.function = self.function, node.name
        for child in node.body + node.args.defaults + [d for d in node.args.kw_defaults if d]:
            self.visit(child)
        self.function = outer

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_AnnAssign(self, node):
        if node.value:
            self.visit(node.value)

    def visit_Subscript(self, node):  # positions in a list are not facts
        self.visit(node.value)

    def visit_JoinedStr(self, node):  # only the {values}, not the text or its format
        for part in node.values:
            if isinstance(part, ast.FormattedValue):
                self.visit(part.value)

    def visit_If(self, node):
        if "__name__" in ast.dump(node.test):
            return
        self.generic_visit(node)

    def visit_BinOp(self, node):
        pair = OPERATORS.get(type(node.op))
        if pair and not any(is_text(side) for side in (node.left, node.right)):
            old, new = pair
            kind = "sign" if old in "+-" else "times"
            names = {"+": ("adds", "adding"), "-": ("subtracts", "subtracting"),
                     "*": ("multiplies", "multiplying"), "/": ("divides", "dividing")}
            self.add(node, kind, self.text.between(node.left, node.right, old), new,
                     f"the program {names[new][0]} instead of {names[old][1]}")
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        pair = OPERATORS.get(type(node.op))
        if pair and not is_text(node.value):
            old, new = pair
            span = self.text.between(node.target, node.value, old + "=")
            self.add(node, "sign" if old in "+-" else "times", span, new + "=",
                     f"a running total uses '{new}' instead of '{old}'")
        self.visit(node.value)

    def visit_UnaryOp(self, node):
        if isinstance(node.op, ast.USub):
            start = self.text.span(node)[0]
            self.add(node, "sign", (start, start + 1), "", "a minus sign is lost")
        self.generic_visit(node)

    def visit_Compare(self, node):
        left = node.left
        for operator, right in zip(node.ops, node.comparators):
            if type(operator) in TURNED:
                old, new = TURNED[type(operator)]
                self.add(node, "comparison", self.text.between(left, right, old), new,
                         f"the test '{old}' is turned into '{new}'")
            if type(operator) in MOVED:
                old, new = MOVED[type(operator)]
                self.add(node, "limit", self.text.between(left, right, old), new,
                         f"the limit itself is treated the other way ('{old}' became '{new}')")
            left = right
        outer, self.in_compare = self.in_compare, True
        self.generic_visit(node)
        self.in_compare = outer

    def visit_Call(self, node):
        name = getattr(node.func, "attr", getattr(node.func, "id", ""))
        if name in NOT_CHANGED:
            return
        if name not in SAME_EITHER_WAY:
            values = [a for a in node.args if not isinstance(a, ast.Starred)]
            self.swaps(node, values)
            self.swaps(node, [k.value for k in node.keywords if k.arg])
        self.generic_visit(node)

    def swaps(self, node, values):
        for first, second in zip(values, values[1:]):
            a, b = self.text.get(first), self.text.get(second)
            if a == b or is_text(first) or is_text(second):
                continue
            (start, middle), (after, end) = self.text.span(first), self.text.span(second)
            new = b + self.text.raw[middle:after].decode("utf-8") + a
            self.add(node, "swap", (start, end), new, f"'{a}' and '{b}' are passed in the wrong order")

    def visit_Constant(self, node):
        value = node.value
        if type(value) not in (int, float):
            return
        choice = self.random_at(node)
        factor = next((f for f in FACTORS if f == value), None)
        if self.in_compare:
            kind, new = "limit", another_number(value, choice)
        elif factor is not None:
            kind, new = "unit", choice.choice(FACTORS[factor])
        else:
            kind, new = "constant", another_number(value, choice)
        names = {"limit": "the limit", "unit": "the conversion factor", "constant": "the number"}
        old = self.text.get(node)
        self.add(node, kind, self.text.span(node), repr(new), f"{names[kind]} {old} became {new!r}")


def is_text(node):
    return isinstance(node, (ast.JoinedStr, ast.List, ast.Tuple)) or (
        isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)))


def list_changes(codes, seed=1):
    """All changes for {file name: code}. The seed only decides which wrong number is used."""
    found = []
    for file, code in codes.items():
        finder = _Finder(file, code, seed)
        finder.visit(ast.parse(code))
        found += finder.found
    return found


def limits_in(codes):
    """Numbers that the code compares with; inputs exactly there show whether a limit matters."""
    found = {0.0}
    for code in codes.values():
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                for part in ast.walk(node):
                    if isinstance(part, ast.Constant) and type(part.value) in (int, float):
                        found.add(float(part.value))
            # named limits such as OLDEST = 50000 at the top of the file
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                if type(node.value.value) in (int, float):
                    found.add(float(node.value.value))
    return sorted(found)
