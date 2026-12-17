"""Facts and constants: which have a source, and does the code use the same value?"""
import ast
import io
import re
import tokenize

MARK = re.compile(r"#.*?\bfact:\s*([\w-]+)")


def is_ordinary(value):
    """0, 1, 2 and powers of ten are not listed: they are everywhere and rarely facts."""
    if value in (0, 1, 2):
        return True
    digits = f"{value:e}".split("e")[0].rstrip("0").rstrip(".")
    return digits == "1"


def numbers_in(code):
    """All numbers written in the code as (line, value, text)."""
    found = []
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            found.append((node.lineno, node.value, ast.get_source_segment(code, node)))
    return sorted(found, key=lambda item: item[0])


def marks_in(code):
    """Comments such as '# fact: libby' as {line: id}."""
    marks = {}
    for token in tokenize.generate_tokens(io.StringIO(code).readline):
        if token.type == tokenize.COMMENT and (match := MARK.search(token.string)):
            marks[token.start[0]] = match.group(1)
    return marks


def source_state(row):
    if not row.source:
        return "no source"
    if not row.opened_by:
        return "source not opened"
    if re.search(r"\b(ai|agent|bot|chatgpt|claude|gemini|copilot)\b", row.opened_by, re.IGNORECASE):
        return "opened by an AI agent only"
    return "opened by a person"


def check_sources(project, codes):
    """Compare the fact rows with the code. `codes` maps file names to their text."""
    facts = {row.id: row for row in project.of_kind("fact")}
    places = {name: [] for name in facts}
    unknown_marks, undeclared, by_value = [], [], {}
    for file, code in codes.items():
        marks, numbers = marks_in(code), numbers_in(code)
        for line, name in marks.items():
            if name not in facts:
                unknown_marks.append({"file": file, "line": line, "id": name})
                continue
            for number in (n for n in numbers if n[0] == line):
                places[name].append((file, line, number[1], number[2]))
        for line, value, text in numbers:
            if line in marks or is_ordinary(value):
                continue
            same = [name for name, row in facts.items() if row.number == value]
            if same:
                by_value.setdefault(same[0], []).append((file, line, value, text))
            else:
                undeclared.append({"file": file, "line": line, "value": text})
    result = []
    for name, row in facts.items():
        # a "# fact:" comment is certain; an equal number elsewhere may be a coincidence
        places[name] = places[name] or by_value.get(name, [])
        equal = [p for p in places[name] if p[2] == row.number]
        if equal:
            in_code, (file, line, _, text) = "same", equal[0]
        elif places[name]:
            in_code, (file, line, _, text) = "different", places[name][0]
        else:
            in_code, file, line, text = "not found", "", 0, ""
        result.append({"id": name, "what": row.what, "value": row.value, "unit": row.unit, "source": row.source,
                       "opened_by": row.opened_by, "opened_on": row.opened_on, "state": source_state(row),
                       "in_code": in_code, "file": file, "line": line, "code_value": text, "note": row.note})
    return {"facts": result, "undeclared": undeclared, "unknown_marks": unknown_marks}


def facts_that_differ(project, codes):
    """Facts whose marked number in the code is not the number in the table."""
    return {fact["id"] for fact in check_sources(project, codes)["facts"] if fact["in_code"] == "different"}
