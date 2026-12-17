"""Tests for Plain Check itself: python -m unittest discover tests"""
import ast
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plain_check import units  # noqa: E402
from plain_check.__main__ import main  # noqa: E402
from plain_check.changes import KINDS, list_changes  # noqa: E402
from plain_check.check import run_all  # noqa: E402
from plain_check.effect import difference  # noqa: E402
from plain_check.report import write_report  # noqa: E402
from plain_check.runner import Outcome, command, compare, fingerprint, printed_value, run  # noqa: E402
from plain_check.sources import check_sources  # noqa: E402
from plain_check.table import Row, TableError, read_project, read_table  # noqa: E402

HEADER = "kind,id,what,inputs,output,value,unit,tolerance,source,opened_by,opened_on,note\n"
PROGRAM = '''import sys
HALF_LIFE = 5.0  # fact: half
def left(dose, hours):
    if hours < 0:
        sys.exit("Error: hours must not be negative")
    return dose * 0.5 ** (hours / HALF_LIFE)
if __name__ == "__main__":
    values = dict(a.lstrip("-").split("=") for a in sys.argv[1:])
    print(f"Amount left: {left(float(values['dose']), float(values['hours'])):.3f} mg")
'''


def answer(value, unit="", tolerance="", output="Amount left"):
    return Row(line=2, kind="answer", id="A", what="", output=output, value=value, unit=unit, tolerance=tolerance)


def says(text):
    return Outcome("answered", text)


class ProjectCase(unittest.TestCase):
    """Makes a small project in a temporary folder."""

    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)

    def project(self, rows, program=PROGRAM, tests=""):
        (self.folder / "program.py").write_text(program, encoding="utf-8")
        (self.folder / "table.csv").write_text(HEADER + rows, encoding="utf-8")
        (self.folder / "plain_check.toml").write_text(
            f'run = "python program.py {{inputs}}"\nfiles = ["program.py"]\ntests = "{tests}"\ntimeout = 5\n', encoding="utf-8")
        return read_project(self.folder)


class UnitTests(unittest.TestCase):
    def test_conversion(self):
        self.assertAlmostEqual(units.factor("mL", "L"), 0.001)
        self.assertAlmostEqual(units.factor("mg/mL", "g/L"), 1)
        self.assertAlmostEqual(units.factor("mol/L", "mM"), 1000)
        self.assertAlmostEqual(units.factor("µg", "mg"), 0.001)

    def test_molar_is_not_metre(self):
        self.assertIsNone(units.factor("M", "m"))

    def test_different_kinds_do_not_fit(self):
        self.assertIsNone(units.factor("g", "L"))
        self.assertIsNone(units.factor("g", "spoon"))


class CompareTests(unittest.TestCase):
    def test_blank_tolerance_is_the_written_rounding(self):
        self.assertTrue(compare(answer("77.4", "g"), says("Amount left: 77.433 g")).right)
        self.assertFalse(compare(answer("77.4", "g"), says("Amount left: 77.46 g")).right)

    def test_percent_tolerance(self):
        self.assertTrue(compare(answer("100", "", "2%"), says("Amount left: 101.9")).right)
        self.assertFalse(compare(answer("100", "", "2%"), says("Amount left: 102.1")).right)

    def test_units_are_converted(self):
        self.assertTrue(compare(answer("0.314", "L"), says("Amount left: 314.47 mL")).right)

    def test_wrong_kind_of_unit_is_wrong(self):
        self.assertFalse(compare(answer("5", "L"), says("Amount left: 5 g")).right)

    def test_missing_unit_is_reported(self):
        verdict = compare(answer("5", "mg"), says("Amount left: 5"))
        self.assertTrue(verdict.right)
        self.assertFalse(verdict.unit_seen)

    def test_greater_than_is_not_an_exact_number(self):
        self.assertFalse(compare(answer("50000"), says("Amount left: > 50000")).right)
        self.assertTrue(compare(answer("> 50000"), says("Amount left: > 50000 years")).right)

    def test_refusal(self):
        self.assertTrue(compare(answer("refuses"), Outcome("refused")).right)
        for outcome in (says("5"), Outcome("crashed"), Outcome("too slow")):
            self.assertFalse(compare(answer("refuses"), outcome).right)

    def test_label_must_be_printed_once(self):
        self.assertEqual(printed_value("t", "total: 4\nt: 2.5"), "2.5")
        self.assertIsNone(printed_value("t", "t: 1\nt: 2"))

    def test_not_a_number_is_wrong(self):
        self.assertFalse(compare(answer("5"), says("Amount left: nan")).right)


class TableTests(ProjectCase):
    def read(self, text):
        path = self.folder / "t.csv"
        path.write_text(text, encoding="utf-8-sig")
        return read_table(path)

    def test_semicolons_from_excel(self):
        rows = self.read('kind;id;what;inputs;output;value\nanswer;A;x;"dose=1; hours=2";Amount left;0.5\n')
        self.assertEqual(rows[0].inputs, {"dose": "1", "hours": "2"})

    def test_clear_messages(self):
        for row, words in (("answer,A,x,dose=1,Amount left,\"0,5\",,,,,,", "with a dot"), ("thing,A,,,,,,,,,,", "first column"),
                           ("answer,A,x,dose 1,Amount left,1,,,,,,", "name=value"), ("fact,A,x,,,five,,,,,,", "must be a number")):
            with self.assertRaisesRegex(TableError, words):
                self.read(HEADER + row + "\n")

    def test_files_outside_the_folder_are_refused(self):
        self.project("must,A,x,,,,,,,,,\n")
        (self.folder / "plain_check.toml").write_text('run = "python x.py"\nfiles = ["../x.py"]\n', encoding="utf-8")
        with self.assertRaises(TableError):
            read_project(self.folder)


class RunnerTests(ProjectCase):
    def test_command(self):
        self.assertEqual(command("python p.py {mode} {inputs}", {"mode": "weigh", "max_dose": "5 mg; rm x"}),
                         ["python", "p.py", "weigh", "--max-dose=5 mg; rm x"])

    def test_outcomes(self):
        for code, how in (("print(1)", "answered"), ("import sys; sys.exit('no')", "refused"), ("1/0", "crashed"), ("while True: pass", "too slow")):
            self.assertEqual(run(["python", "-c", code], self.folder, 2).how, how)


class ChangeTests(unittest.TestCase):
    CODE = ("def f(a, b):\n    '''Doc 5 - 3'''\n    if a < 60 and b >= 2:  # 1 < 2\n        return -a * 1000 + g(a, b) / 8.31\n"
            "    return f'{a:.2f}' + 'x'\n")

    def test_every_change_is_one_valid_different_program(self):
        changes = list_changes({"p.py": self.CODE})
        self.assertEqual({c.kind for c in changes}, set(KINDS))
        for change in changes:
            ast.parse(change.code)
            self.assertNotEqual(change.code, self.CODE)
            differing = [i for i, (x, y) in enumerate(zip(self.CODE.splitlines(), change.code.splitlines()), 1) if x != y]
            self.assertEqual(differing, [change.line])
            self.assertIn("Doc 5 - 3", change.code)
            self.assertIn(":.2f", change.code)

    def test_operator_next_to_comment_and_brackets(self):
        code = "x = (a  # plus +\n     ) - (\n     b)\n"
        self.assertEqual([c.code for c in list_changes({"p.py": code})], ["x = (a  # plus +\n     ) + (\n     b)\n"])

    def test_letters_outside_ascii(self):
        changes = list_changes({"p.py": "name = 'oʻzbek'; x = y - z\n"})
        self.assertEqual([c.code for c in changes], ["name = 'oʻzbek'; x = y + z\n"])

    def test_same_seed_same_changes(self):
        self.assertEqual(list_changes({"p.py": self.CODE}, 3), list_changes({"p.py": self.CODE}, 3))


class EffectTests(unittest.TestCase):
    def test_same_amount_in_another_unit_is_no_effect(self):
        self.assertAlmostEqual(difference(says("V: 950.00 uL"), says("V: 0.95 mL"))[0], 0)

    def test_wrong_number(self):
        self.assertAlmostEqual(difference(says("V: 2 g"), says("V: 3 g"))[0], 0.5)

    def test_equal_runs(self):
        self.assertIsNone(difference(says("V: 2 g"), says("V: 2 g")))

    def test_extra_line(self):
        self.assertIn("appears", difference(says("V: 2 g"), says("V: 2 g\nWarning"))[1])


class SourceTests(ProjectCase):
    def test_states(self):
        rows = ("fact,half,Half-life,,,5.0,hours,,http://x,Dilnoza,2026-12-01,\nfact,ai,By an agent,,,3,,,http://x,AI agent,2026-12-01,\n"
                "fact,nobody,Not opened,,,4,,,http://x,,,\nfact,none,No source,,,6,,,,,,\n")
        project = self.project(rows)
        result = check_sources(project, {"program.py": PROGRAM + "x = 8.314\n"})
        self.assertEqual([f["state"] for f in result["facts"]],
                         ["opened by a person", "opened by an AI agent only", "source not opened", "no source"])
        self.assertEqual([f["in_code"] for f in result["facts"]], ["same", "not found", "not found", "not found"])
        self.assertIn("8.314", [u["value"] for u in result["undeclared"]])

    def test_different_number_in_the_code(self):
        project = self.project("fact,half,Half-life,,,5.7,hours,,,,,\n")
        fact = check_sources(project, {"program.py": PROGRAM})["facts"][0]
        self.assertEqual((fact["in_code"], fact["code_value"]), ("different", "5.0"))


class WholeRunTests(ProjectCase):
    GOOD = ("must,A,Amount left,,,,,,,,,\nmust,B,Nothing tests this,,,,,,,,,\nfact,half,Half-life,,,5.0,hours,,,,,\n"
            "answer,A,One half-life,dose=100; hours=5,Amount left,50,mg,,definition,,,\n")

    def test_right_program(self):
        project = self.project(self.GOOD)
        before = fingerprint(self.folder)
        result = run_all(project, most=0)
        self.assertTrue(result["answers"][0]["right"])
        self.assertTrue(result["original_untouched"])
        self.assertEqual(fingerprint(self.folder), before)
        tried = result["errors"]["tried"]
        self.assertTrue(any(t["by_table"] for t in tried))
        limit = next(t for t in tried if t["kind"] == "comparison")
        self.assertTrue(limit["by_table"])
        page = write_report(result)
        self.assertIn("doesn't say that the program is correct", page)
        self.assertIn("Nothing tests this", page)

    def test_wrong_program_is_reported(self):
        result = run_all(self.project(self.GOOD, PROGRAM.replace("5.0", "6.0")), most=5)
        self.assertFalse(result["answers"][0]["right"])
        page = write_report(result)
        self.assertIn("Problems found", page)
        self.assertIn("the program uses 6.0", page)

    def test_program_that_changes_its_own_file_cannot_reach_the_original(self):
        program = PROGRAM + "    open('program.py', 'w').write('broken')\n"
        project = self.project(self.GOOD, program)
        run_all(project, most=3)
        self.assertEqual((self.folder / "program.py").read_text(encoding="utf-8"), program)

    def test_failing_own_tests_are_left_out(self):
        result = run_all(self.project(self.GOOD, tests="python -c 1/0"), most=3)
        self.assertFalse(result["errors"]["tests_pass"])
        self.assertIn("own tests fail without any change", write_report(result))

    def test_text_from_the_table_cannot_become_html(self):
        page = write_report(run_all(self.project(self.GOOD.replace("One half-life", "<script>x</script>")), most=1))
        self.assertNotIn("<script>", page)


class CommandLineTests(ProjectCase):
    def call(self, *words):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([str(w) for w in words])
        return code, out.getvalue() + err.getvalue()

    def test_new_makes_a_readable_project_and_keeps_old_files(self):
        self.assertEqual(self.call("new", self.folder)[0], 0)
        (self.folder / "my_program.py").write_text("", encoding="utf-8")
        self.assertEqual(len(read_project(self.folder).rows), 4)
        self.assertIn("left as it is", self.call("new", self.folder)[1])

    def test_nothing_runs_without_agreement(self):
        self.project(WholeRunTests.GOOD, "open('ran.txt', 'w')\n")
        stdin, sys.stdin = sys.stdin, io.StringIO("")
        self.addCleanup(setattr, sys, "stdin", stdin)
        code, text = self.call("answers", self.folder)
        self.assertEqual(code, 2)
        self.assertIn("RUN this program", text)

    def test_answers_exit_code(self):
        self.project(WholeRunTests.GOOD)
        self.assertEqual(self.call("answers", self.folder, "--yes")[0], 0)
        self.project(WholeRunTests.GOOD.replace(",50,", ",51,"))
        self.assertEqual(self.call("answers", self.folder, "--yes")[0], 1)

    def test_javascript_is_not_yet_supported(self):
        self.project("answer,A,x,dose=1,y,1,,,,,,\n")
        (self.folder / "p.js").write_text("", encoding="utf-8")
        (self.folder / "plain_check.toml").write_text('run = "node p.js"\nfiles = ["p.js"]\n', encoding="utf-8")
        code, text = self.call("check", self.folder, "--yes", "--out", self.folder / "r.html")
        self.assertEqual(code, 2)
        self.assertIn("only in Python files", text)


if __name__ == "__main__":
    unittest.main()
