"""Changes that must not matter: the same calculation written in another way."""
import ast

from plain_check.changes import is_text

MIRROR = {ast.Lt: ast.Gt, ast.Gt: ast.Lt, ast.LtE: ast.GtE, ast.GtE: ast.LtE, ast.Eq: ast.Eq}


def rewrites(node):
    """Harmless versions of one expression as (words, new expression)."""
    if isinstance(node, ast.BinOp) and not is_text(node.left) and not is_text(node.right):
        if isinstance(node.op, (ast.Add, ast.Mult)):
            yield "order of two numbers", ast.BinOp(node.right, node.op, node.left)
        if isinstance(node.op, ast.Sub):
            yield "a - b as -(b - a)", ast.UnaryOp(ast.USub(), ast.BinOp(node.right, ast.Sub(), node.left))
        if isinstance(node.op, ast.Div):
            yield "a / b as a * (1 / b)", ast.BinOp(node.left, ast.Mult(), ast.BinOp(ast.Constant(1), ast.Div(), node.right))
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in MIRROR:
        yield "a < b as b > a", ast.Compare(node.comparators[0], [MIRROR[type(node.ops[0])]()], [node.left])


class _Replace(ast.NodeTransformer):
    def __init__(self, target, new):
        self.target, self.new = target, new

    def visit(self, node):
        if node is self.target:
            return ast.copy_location(self.new, node)
        return self.generic_visit(node)


def list_harmless(code):
    found = []
    spots = sum(1 for _ in ast.walk(ast.parse(code)))
    for position in range(spots):
        tree = ast.parse(code)  # a fresh tree each time, because the change is made in place
        node = list(ast.walk(tree))[position]
        for words, new in list(rewrites(node)):
            changed = ast.unparse(ast.fix_missing_locations(_Replace(node, new).visit(tree)))
            if "__name__" not in ast.unparse(node):
                found.append({"line": node.lineno, "words": words, "code": changed})
    return found
