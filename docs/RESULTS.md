# First results, December 2026

These numbers come from `python benchmark/summarise.py`, which reads the saved runs in `benchmark/results/`.

**Read this first.** There are three small programs. One AI agent wrote the programs, their tests and the tables. Nobody outside has used Plain Check. The numbers show that the method runs. They don't show that it works for other people.

## Planted errors in one run (seed 1)

| Program | Changed a result | Own tests noticed | Table noticed | Either | Only the table noticed |
| --- | ---: | ---: | ---: | ---: | ---: |
| radiocarbon | 47 | 31 | 40 | 43 | 12 |
| lab_solution | 47 | 25 | 32 | 42 | 17 |
| two_groups | 147 | 126 | 126 | 135 | 9 |
| **All** | **241** | **182** | **198** | **220** | **38** |

26 more planted errors had no effect that we could find. Five runs with different seeds gave nearly the same counts. They repeat almost the same errors, so they aren't 1,205 independent cases.

## What it missed

- In this run, 43 of the 241 errors got past the table, and 21 got past the table and the tests together.
- It is weak at limits such as "refuse values above X". Over five runs the table noticed 35 of 110.
- Of 12 planted misunderstandings, for example "the p value is one-sided", the known answers or the facts noticed 10. They missed 2.

## Not done

A comparison with cosmic-ray was started and not finished, so there is no claim about it here.
