"""Write the result as one HTML page that can be read without knowing how to program."""
from html import escape

from .table import REFUSES

STYLE = """
:root{--ink:#1d2327;--soft:#5b6670;--line:#d9dee2;--paper:#fff;--back:#f4f6f7;
--ok:#1f6f54;--okb:#e8f3ee;--not:#8a5a00;--notb:#fdf4e1;--exp:#3d4f8f;--expb:#ebeef8;--bad:#a3262a;--badb:#fbeaea}
*{box-sizing:border-box}body{margin:0;background:var(--back);color:var(--ink);font:16px/1.5 "Segoe UI",system-ui,sans-serif}
main{max-width:1080px;margin:0 auto;padding:28px 24px 48px}
h1{font-size:27px;line-height:1.25;margin:0 0 4px}h2{font-size:20px;margin:36px 0 8px}h3{font-size:16px;margin:0 0 8px}
p{margin:0 0 10px}.soft{color:var(--soft)}.small{font-size:14px}
.notice{background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:14px 16px;margin:16px 0}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:16px 0}
.box{border-radius:8px;padding:14px 16px;border:1px solid}.box ul{margin:0;padding-left:18px}.box li{margin:0 0 7px}
.ok{background:var(--okb);border-color:#b9d9cb}.ok h3{color:var(--ok)}
.not{background:var(--notb);border-color:#ecd8a8}.not h3{color:var(--not)}
.exp{background:var(--expb);border-color:#c6cee9}.exp h3{color:var(--exp)}
.bad{background:var(--badb);border-color:#e9bcbd}.bad h3{color:var(--bad)}
.wide{overflow-x:auto;background:var(--paper);border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;vertical-align:top;padding:8px 12px;border-top:1px solid var(--line)}
thead th{border-top:0;color:var(--soft);font-weight:600;font-size:14px}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.tag{font-weight:600;white-space:nowrap}.t-ok{color:var(--ok)}.t-not{color:var(--not)}.t-exp{color:var(--exp)}.t-bad{color:var(--bad)}
code{font:13.5px/1.45 Consolas,Menlo,monospace;background:#eef1f3;padding:1px 4px;border-radius:3px;overflow-wrap:anywhere}
.miss{background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:0 0 10px}
.miss p{margin:0 0 4px}a{color:#24508f;overflow-wrap:anywhere}details{margin:10px 0}summary{cursor:pointer;color:#24508f}
@media(max-width:760px){.three{grid-template-columns:1fr}}@media print{body{background:#fff}.miss,tr{break-inside:avoid}}
"""


def first_up(text):
    return text[0].upper() + text[1:]


def count(number, one, many=None):
    return f"{number} {one if number == 1 else many or one + 's'}"


def inputs_text(inputs):
    return ", ".join(f"{name.replace('_', ' ')} = {value}" for name, value in inputs.items())


def source_html(text):
    start = text.find("http")
    if start < 0:
        return escape(text) or "&ndash;"
    end = text.find(" (", start)
    link, rest = (text[start:end], text[end:]) if end > 0 else (text[start:], "")
    shown = link.split("//")[-1]
    shown = shown if len(shown) < 40 else shown[:36] + "..."
    return f'{escape(text[:start])}<a href="{escape(link, quote=True)}">{escape(shown)}</a>{escape(rest)}'


def sort_errors(tried):
    """Split the planted errors by what the researcher should do about them."""
    groups = {"noticed": [], "missed": [], "small": [], "no effect": []}
    for item in tried:
        if item["by_table"] or item["by_facts"]:
            groups["noticed"].append(item)
        elif item["effect"] is None:
            groups["no effect"].append(item)
        elif item["effect"]["size"] < 0.01:
            groups["small"].append(item)
        else:
            groups["missed"].append(item)
    return groups


def requirement_state(must, answers):
    own = [a for a in answers if a["id"] == must["id"]]
    if not own:
        return "t-not", "Not checked", "no known answer in the table"
    if all(a["right"] for a in own):
        return "t-ok", "Examples right", count(len(own), "known answer")
    return "t-bad", "Wrong", f"{sum(not a['right'] for a in own)} of {count(len(own), 'known answer')} wrong"


def summary(result, groups):
    """The lists for the boxes at the top: problems, checked, not checked, needs an expert."""
    answers, sources, errors = result["answers"], result["sources"], result["errors"]
    facts, tried = sources["facts"], errors["tried"]
    problems, checked, unchecked, expert = [], [], [], []

    wrong = [a for a in answers if not a["right"]]
    right = len(answers) - len(wrong)
    if wrong:
        problems.append(f"{count(len(wrong), 'known answer')} out of {len(answers)} came out wrong.")
    for fact in facts:
        if fact["in_code"] == "different":
            problems.append(f"{escape(fact['what'])}: your table says {escape(fact['value'])}, "
                            f"the program uses {escape(fact['code_value'])} (line {fact['line']}).")
    if answers:
        checked.append(f"{right} of {count(len(answers), 'known answer')} came out right.")
    opened = [f for f in facts if f["state"] == "opened by a person"]
    if opened:
        checked.append(f"{count(len(opened), 'fact')} of {len(facts)}: a person is recorded as having opened the source.")
    same = [f for f in facts if f["in_code"] == "same"]
    if same:
        checked.append(f"{count(len(same), 'fact')} of {len(facts)}: the program uses the number in your table.")
    if tried:
        checked.append(f"Your table noticed {len(groups['noticed'])} of {count(len(tried), 'planted error')}.")

    open_musts = [m for m in result["must"] if not any(a["id"] == m["id"] for a in answers)]
    if open_musts:
        unchecked.append(f"{count(len(open_musts), 'requirement')} without any known answer: "
                         + "; ".join(escape(m["what"]) for m in open_musts) + ".")
    for state, words in (("no source", "without a source"), ("source not opened", "with a source that nobody has recorded as opened"),
                         ("opened by an AI agent only", "with a source opened by an AI agent but not by a person")):
        hits = [f for f in facts if f["state"] == state]
        if hits:
            unchecked.append(f"{count(len(hits), 'fact')} {words}.")
    if sources["undeclared"]:
        unchecked.append(f"{count(len(sources['undeclared']), 'number')} in the program that your table doesn't mention.")
    missing = [f for f in facts if f["in_code"] == "not found"]
    if missing:
        unchecked.append(f"{count(len(missing), 'fact')} in your table that the program doesn't seem to use.")
    if groups["missed"]:
        unchecked.append(f"{count(len(groups['missed']), 'planted error')} changed the result, and your table didn't notice.")
    if not answers:
        unchecked.append("There are no known answers, so nothing was compared.")

    expert += [escape(item["what"]) for item in result["expert"]]
    if groups["no effect"]:
        expert.append(f"{count(len(groups['no effect']), 'planted error')} had no effect that Plain Check could see. "
                      "They may be harmless, or the right input wasn't tried.")
    if groups["small"]:
        expert.append(f"{count(len(groups['small']), 'planted error')} changed a result by less than 1%.")
    if any(not a["steady"] for a in answers):
        expert.append("The program gave different results in two equal runs.")
    if any(not a["unit_seen"] for a in answers):
        expert.append("Some results are printed without the unit that your table expects.")
    expert.append("Whether the method itself suits your data.")
    return problems, checked, unchecked, expert


def box(kind, title, items, empty):
    lines = "".join(f"<li>{item}</li>" for item in items) or f"<li>{empty}</li>"
    return f'<section class="box {kind}"><h3>{title}</h3><ul>{lines}</ul></section>'


def answers_html(result):
    rows = []
    for a in result["answers"]:
        label = "the program refuses" if a["expected"] == REFUSES else f"{a['output']}: {a['expected']} {a['unit']}".strip()
        tolerance = f" (&plusmn; {escape(a['tolerance'])})" if a["tolerance"] else ""
        tag = '<span class="tag t-ok">Right</span>' if a["right"] else '<span class="tag t-bad">Wrong</span>'
        notes = ("" if a["steady"] else "<br>Differs from run to run") + ("" if a["unit_seen"] else "<br>Unit not printed")
        rows.append(f"<tr><td>{tag}{notes}</td><td>{escape(a['what'])}<br><span class='soft small'>"
                    f"{escape(inputs_text(a['inputs']))}</span></td><td>{escape(label)}{tolerance}</td>"
                    f"<td>{escape(a['got'])}</td><td class='small'>{source_html(a['source'])}</td></tr>")
    return ("<div class='wide'><table><thead><tr><th>Result</th><th>Example</th><th>Expected</th><th>The program gave</th>"
            f"<th>Where the answer comes from</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>")


def sources_html(sources):
    looks = {"opened by a person": "t-ok", "same": "t-ok", "different": "t-bad"}
    words = {"same": "same number", "different": "different number", "not found": "not found"}
    rows = []
    for f in sources["facts"]:
        place = f"<br><span class='soft small'>{escape(f['file'])}, line {f['line']}: {escape(f['code_value'])}</span>" if f["file"] else ""
        when = f"<br><span class='soft small'>{escape(f['opened_by'])}, {escape(f['opened_on'])}</span>" if f["opened_by"] else ""
        rows.append(f"<tr><td>{escape(f['what'])}</td><td class='n'>{escape(f['value'])} {escape(f['unit'])}</td>"
                    f"<td><span class='tag {looks.get(f['state'], 't-not')}'>{first_up(f['state'])}</span>{when}</td>"
                    f"<td class='small'>{source_html(f['source'])}</td>"
                    f"<td><span class='tag {looks.get(f['in_code'], 't-not')}'>{first_up(words[f['in_code']])}</span>{place}</td></tr>")
    html = ("<div class='wide'><table><thead><tr><th>Fact</th><th class='n'>Your table</th><th>Source</th><th>Link</th>"
            f"<th>In the program</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>") if rows else "<p>The table lists no facts.</p>"
    if sources["undeclared"]:
        items = ", ".join(f"<code>{escape(u['value'])}</code> ({escape(u['file'])}, line {u['line']})" for u in sources["undeclared"])
        html += (f"<p style='margin-top:12px'>Numbers in the program that your table doesn't mention: {items}. "
                 "Ask the person or agent who wrote the program what each one is.</p>")
    for mark in sources["unknown_marks"]:
        html += f"<p>Line {mark['line']} is marked as fact '{escape(mark['id'])}', which is not in your table.</p>"
    return html


def counts_html(result):
    tried, with_tests = result["errors"]["tried"], result["errors"]["tests_pass"]
    rows = []
    for kind, name in list(result["kinds"].items()) + [("", "All")]:
        own = [t for t in tried if kind in ("", t["kind"])]
        if not own:
            continue
        table = [t["by_table"] or t["by_facts"] for t in own]
        tests = f"<td class='n'>{sum(t['by_tests'] for t in own)}</td>" if with_tests else ""
        both = f"<td class='n'>{sum(a or t['by_tests'] for a, t in zip(table, own))}</td>" if with_tests else ""
        mark = ("<strong>", "</strong>") if not kind else ("", "")
        rows.append(f"<tr><td>{mark[0]}{first_up(name)}{mark[1]}</td><td class='n'>{len(own)}</td>"
                    f"<td class='n'>{sum(table)}</td>{tests}{both}</tr>")
    extra = "<th class='n'>Noticed by the program's own tests</th><th class='n'>Noticed by either</th>" if with_tests else ""
    return ("<div class='wide'><table><thead><tr><th>Kind of error</th><th class='n'>Planted</th>"
            f"<th class='n'>Noticed by your table</th>{extra}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>")


def missed_html(item):
    effect = item["effect"]
    tests = {True: "The program's own tests noticed it.", False: "The program's own tests didn't notice it either.", None: ""}[item["by_tests"]]
    return (f"<div class='miss'><p><strong>{escape(first_up(item['words']))}</strong> "
            f"<span class='soft'>in {escape(item['where'])} ({escape(item['file'])}, line {item['line']})</span></p>"
            f"<p>Was: <code>{escape(item['before'])}</code><br>Changed to: <code>{escape(item['after'])}</code></p>"
            f"<p>Example: with {escape(inputs_text(effect['inputs']))}, {escape(effect['words'])}. {tests}</p></div>")


def quiet_html(items):
    rows = "".join(f"<tr><td>{escape(first_up(i['words']))}<br><span class='soft small'>{escape(i['where'])} "
                   f"({escape(i['file'])}, line {i['line']})</span></td><td><code>{escape(i['after'])}</code></td></tr>" for i in items)
    return f"<div class='wide'><table><thead><tr><th>Change</th><th>The changed line</th></tr></thead><tbody>{rows}</tbody></table></div>"


def write_report(result, shown=8):
    errors = result["errors"]
    groups = sort_errors(errors["tried"])
    problems, checked, unchecked, expert = summary(result, groups)
    missed = sorted(groups["missed"], key=lambda i: (bool(i["by_tests"]), -i["effect"]["size"]))
    parts = [
        f"<h1>{escape(result['name'])}</h1>",
        f"<p class='soft'>Plain Check {escape(result['plain_check'])} report, {escape(result['date'])}. "
        f"Files: {escape(', '.join(result['files']))}. Seed {result['seed']}.</p>",
        "<p class='notice'><strong>This page doesn't say that the program is correct.</strong> It says which parts were checked, "
        "which weren't, and what only an expert can judge. A known answer that comes out right says something about that example only.</p>",
    ]
    if problems:
        parts.append(box("bad", "Problems found", problems, ""))
    parts.append("<div class='three'>" + box("ok", "Checked", checked, "Nothing yet")
                 + box("not", "Not checked", unchecked, "Nothing on this list")
                 + box("exp", "Needs an expert", expert, "Nothing on this list") + "</div>")
    if result["must"]:
        parts.append("<h2>What must be right</h2><div class='wide'><table><tbody>")
        for must in result["must"]:
            look, word, why = requirement_state(must, result["answers"])
            parts.append(f"<tr><td>{escape(must['what'])}</td><td><span class='tag {look}'>{word}</span></td><td class='soft'>{why}</td></tr>")
        parts.append("</tbody></table></div>")
    parts += ["<h2>1. Known answers</h2>", answers_html(result) if result["answers"] else "<p>The table has no known answers.</p>"]
    parts += ["<h2>2. Facts and their sources</h2>",
              "<p class='soft'>Plain Check doesn't open the links. It shows what people have recorded.</p>", sources_html(result["sources"])]
    parts += ["<h2>3. Planted errors</h2>",
              f"<p>Plain Check made {count(len(errors['tried']), 'small wrong change')} "
              f"(out of {errors['possible']} possible ones), each in a separate temporary copy, and ran the checks again. "
              "An error that nobody notices shows where a real mistake could hide.</p>"]
    if errors["tests_given"] and not errors["tests_pass"]:
        parts.append("<p><strong>The program's own tests fail without any change, so they were left out of this part.</strong></p>")
    parts.append(counts_html(result))
    if missed:
        parts.append(f"<h2>Errors that your table didn't notice</h2><p>{count(len(missed), 'planted error')} changed what the program prints. "
                     "For each one, find out in another way what the program should do with the inputs shown, and add that as a known answer. "
                     + (f"The {shown} most visible ones come first.</p>" if len(missed) > shown else "</p>"))
        parts += [missed_html(i) for i in missed[:shown]]
        if missed[shown:]:
            parts.append(f"<details><summary>Show the other {len(missed) - shown}</summary>" + "".join(missed_html(i) for i in missed[shown:]) + "</details>")
    quiet = groups["small"] + groups["no effect"]
    if quiet:
        parts.append(f"<h2>For an expert</h2><p>{count(len(quiet), 'planted error')} had no effect, or a very small one, on "
                     f"{errors['other_inputs']} sets of inputs. Plain Check can't tell whether they matter.</p>"
                     f"<details><summary>Show the list</summary>{quiet_html(quiet)}</details>")
    parts.append("<h2>About this page</h2><p class='soft'>" + ("The original files were not changed: their fingerprint is the same before and after. "
                 if result["original_untouched"] else "<strong>The files changed while Plain Check was running. The program may write into its own folder. "
                 "Check your copy.</strong> ") + "Plain Check doesn't send anything over the network. The checked program was run on this computer.</p>")
    return ("<!DOCTYPE html>\n<html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Plain Check: {escape(result['name'])}</title><style>{STYLE}</style></head><body><main>\n" + "\n".join(parts) + "\n</main></body></html>\n")
