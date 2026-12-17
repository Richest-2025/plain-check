"""Command line: python -m plain_check new FOLDER | check FOLDER | answers FOLDER"""
import argparse
import json
import sys
from pathlib import Path

from .check import check_answers, run_all
from .report import sort_errors, write_report
from .table import COLUMNS, TableError, read_project

WARNING = ("Plain Check will RUN this program, and many slightly broken copies of it, on this computer.\n"
           "It works in temporary copies with a time limit, but it is not a safe box: the program can still\n"
           "read and write other files and use the network. Only check programs that you would run yourself.")
SETTINGS = '''name  = "My program"
run   = "python my_program.py {inputs}"     # {inputs} becomes --name=value for each input
tests = "python -m unittest"                # the program's own tests; leave "" if there are none
files = ["my_program.py"]                   # where errors may be planted
table = "table.csv"
timeout = 10                                # seconds for one run
'''
EXAMPLE_ROWS = [
    "must,A1,Say here in one sentence what must be right,,,,,,,,,",
    "fact,my_constant,A number that the program relies on,,,5730,years,,link to the source,,,",
    "answer,A1,A result that you already know,dose=100; hours=5,Amount left,50,mg,0.5,where you know it from,,,",
    "expert,E1,A question that only an expert can answer,,,,,,,,,",
]


def new(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in (("plain_check.toml", SETTINGS), ("table.csv", "\n".join([",".join(COLUMNS)] + EXAMPLE_ROWS) + "\n")):
        if (folder / name).exists():
            print(f"{name} is already there and was left as it is.")
        else:
            (folder / name).write_text(text, encoding="utf-8-sig" if name.endswith("csv") else "utf-8")
            print(f"Made {folder / name}")


def agreed(args):
    print(WARNING, file=sys.stderr)
    if args.yes:
        return True
    if not sys.stdin.isatty():
        print("Add --yes to agree.", file=sys.stderr)
        return False
    return input("Continue? (yes/no) ").strip().lower() in ("y", "yes")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="plain_check", description="Test a program that you can't read.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("new", help="make an empty table and settings file").add_argument("folder", type=Path)
    for name, text in (("check", "run all three checks and write the report"), ("answers", "run only the known answers")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("folder", type=Path)
        sub.add_argument("--yes", action="store_true", help="I agree that the program is run on this computer")
        if name == "check":
            sub.add_argument("--out", type=Path, default=Path("plain_check_report.html"))
            sub.add_argument("--json", type=Path, help="also save all results as JSON")
            sub.add_argument("--seed", type=int, default=1)
            sub.add_argument("--max-errors", type=int, default=80, help="how many errors to plant; 0 means all")
            sub.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            new(args.folder)
            return 0
        project = read_project(args.folder)
        if not agreed(args):
            return 2
        if args.command == "answers":
            answers = check_answers(project)
            for a in answers:
                print(f"{'right' if a['right'] else 'WRONG'}  {a['what']}: expected {a['expected']} {a['unit']}, got {a['got']}")
            return int(any(not a["right"] for a in answers))
        result = run_all(project, args.seed, args.max_errors, args.workers)
    except TableError as problem:
        print(f"Plain Check can't start. {problem}", file=sys.stderr)
        return 2
    args.out.write_text(write_report(result), encoding="utf-8")
    if args.json:
        args.json.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    groups, answers = sort_errors(result["errors"]["tried"]), result["answers"]
    print(f"Known answers right: {sum(a['right'] for a in answers)} of {len(answers)}")
    print(f"Planted errors noticed by your table: {len(groups['noticed'])} of {len(result['errors']['tried'])}")
    print(f"Report: {args.out}")
    different = any(f["in_code"] == "different" for f in result["sources"]["facts"])
    return int(different or any(not a["right"] for a in answers))


if __name__ == "__main__":
    sys.exit(main())
