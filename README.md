# Plain Check

Plain Check helps researchers test a program that they can't read, for example one that an AI agent wrote for them.

You fill in a table: what must be right, where each number comes from, and a few results that you already know. Plain Check runs the program against the table and writes one page that keeps three things apart: what was checked, what wasn't, and what needs an expert. It never says that a program is correct.

This is a first prototype (version 0.1.0, December 2026). It has no users yet, and the measurements so far cover three small example programs.

**AI agents wrote this code.** Claude, in Claude Code, wrote the program, its tests, the examples and these pages from requirements set by Sardor Shoyimov, who isn't a programmer. No professional developer has reviewed or audited it yet. [More about this and about the sources](docs/SOURCES.md).

![The top of a sample report](docs/sample_report.png)

The full sample page is [docs/sample_report.html](docs/sample_report.html).

## What it checks

1. **Known answers.** It runs the program on your examples and compares the results, with tolerances and units. `314.47 mL` matches `0.314 L`. An example can also say that the program must refuse an input.
2. **Sources.** It lists the facts in your table and shows which have no source, which have a source that nobody has recorded as opened, and which were opened only by an AI agent. It also shows where the program uses a different number, and which numbers in the code your table doesn't mention. It doesn't open the links.
3. **Planted errors.** It makes small wrong changes in temporary copies of the code: a sign, a number, a conversion factor, a comparison, a limit, or two swapped values. Then it repeats your known answers and, separately, the program's own tests. If nobody notices a change, it looks for an input where the result differs and shows you that input, so that you can add it to the table.

## Try it in five minutes

You need Python 3.11 or newer. There is nothing else to install: download this folder and open a terminal in it. All 36 of its own tests pass with Python 3.12 on Windows 11. It hasn't been tested on other systems or Python versions.

```
python -m plain_check check examples/radiocarbon --yes --out report.html
```

Then open `report.html` in a browser. It takes about 20 seconds.

If you'd like a command that works in any folder, run `pip install .` here. After that you can write `plain-check` instead of `python -m plain_check`.

For your own program:

```
python -m plain_check new my_check
```

This makes two files in the folder `my_check`. Copy your program into the same folder and fill them in:

- `table.csv` opens in Excel or LibreOffice. Save it as "CSV UTF-8".
- `plain_check.toml` says how to start the program. You can ask the agent that wrote the program to fill in this file.

Then run `python -m plain_check check my_check`.

### The table

| First column | What the row says | Columns to fill in |
| --- | --- | --- |
| `must` | Something that must be right | `id`, `what` |
| `fact` | A number that the program relies on | `id`, `what`, `value`, `unit`, `source`, `opened_by`, `opened_on` |
| `answer` | A result that you already know | `id` (of the `must` row), `what`, `inputs`, `output`, `value`, `unit`, `tolerance`, `source` |
| `expert` | A question for an expert | `id`, `what` |

- `inputs` looks like `dose=100; hours=5`. The program gets it as `--dose=100 --hours=5`.
- `output` is the label that the program prints before the result, as in `Amount left: 50 mg`.
- `tolerance` can be `0.5` or `2%`. If it's empty, the result must match the digits that you wrote.
- Write `refuses` as the value if the program must reject the input.
- A comment such as `# fact: half_life` in the code connects a number with the `fact` row of that name.

## Is it safe to run?

Plain Check **runs the program**, and many slightly broken copies of it, on your computer. It works in temporary copies with a time limit, and it compares the fingerprint of the original folder before and after. It isn't a sandbox. A program can still write to other folders, use the network and read the environment variables of your terminal, which may contain passwords or keys. So check only programs that you would run yourself. Plain Check itself doesn't use the network.

## What other tools already do

Planting errors to test the tests is called mutation testing, and it's decades old.

| Tool | What it already solves |
| --- | --- |
| [mutmut](https://mutmut.readthedocs.io/) and [cosmic-ray](https://pypi.org/project/cosmic-ray/) (Python), [Stryker](https://stryker-mutator.io/) (JavaScript, C#, Scala) | Planting errors and counting what the tests catch. They are maintained, faster on large projects and far more complete. mutmut and Stryker also write HTML reports. |
| [MutPy](https://pypi.org/project/MutPy/) | The same for older Python versions. Its last release was in 2019. |
| [MATmute](https://matmute.sourceforge.net/) (about 2008) | Planted errors for scientists' own MATLAB code. Hook and Kelly used it to study scientific software ([2009](https://doi.org/10.1109/MCSE.2009.200)). This is the closest earlier idea that we found. |
| [Hypothesis](https://pypi.org/project/hypothesis/) | Searches thousands of inputs for one that breaks a rule. It's much stronger than the search in Plain Check, but someone has to write the rule in Python. |
| [FitNesse](https://en.wikipedia.org/wiki/FitNesse) | Lets people who don't program write tests as tables. A programmer has to connect the tables to the program. |
| [Mutahunter](https://github.com/codeintegrity-ai/mutahunter) | Uses a language model to plant more realistic errors. |
| [scicode-lint](https://arxiv.org/abs/2603.17893) | Looks for mistakes of method in scientific Python code, such as data leakage. |

If you can program, use mutmut or cosmic-ray.

What Plain Check adds is the way these parts are put together for someone who can't read code:

- the table is the test, and no test code is needed;
- the same page covers where the numbers come from, and whether the code uses them;
- a missed error is shown as an input and two results, not as a code difference only;
- your table and the program's own tests are counted separately.

We searched the web on 16 December 2026 and found no tool that does all of this. The search was short, so there may be one.

## First results

In one run, Plain Check planted 241 errors that changed the results of three small programs. The programs' own tests noticed 182. The table noticed 198, including 38 that the tests missed. Together they noticed 220.

This is weak evidence: one AI agent wrote the programs, the tests and the tables. [All numbers and what was missed](docs/RESULTS.md).

## Limits

- Only Python programs that start from the command line and print labelled results. JavaScript: not yet. Notebooks and programs that only write files or draw plots: not yet.
- Each input can be a word, a number, a number with a unit or a list of numbers.
- Planted errors are simple. They don't show a wrong method, a wrong idea that the table shares, or missing code.
- "No effect seen" means that about 80 other inputs showed no difference. It doesn't mean harmless.
- A table filled in by the same AI agent that wrote the program has the same weakness as tests written by that agent. The known answers have to come from somewhere else.
- Programs that give a different result each time are pointed out but not handled.
- It starts the program hundreds of times, so a program that needs a minute per run is too slow for it.

## For developers

```
python -m unittest discover tests        # tests of Plain Check itself
python benchmark/measure.py              # repeat the measurements
python benchmark/summarise.py            # print the tables in docs/RESULTS.md
```

The code has no dependencies outside the standard library.

## Licence

Apache-2.0, see [LICENSE](LICENSE). You may use, change and share it, also in commercial work, if you keep the licence and say what you changed. It comes without any warranty.

Plain Check is a separate project. It contains no code from any commercial product.
