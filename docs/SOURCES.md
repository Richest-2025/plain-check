# Where everything comes from

**Code.** AI agents (Claude, in Claude Code) wrote all the code, the tests, the example programs, their tables and these pages in December 2026, from requirements set by Sardor Shoyimov. No code was knowingly copied from another project. Nobody who programs professionally has reviewed it yet.

**Dependencies.** None. Plain Check uses only the Python standard library. `setuptools` (MIT) is used when you install it with pip.

**Numbers in the examples.** The tables use single numbers, with a link to each source. No text, figures or data files were copied.

| Example | Sources of the numbers |
| --- | --- |
| lab_solution | OpenStax Chemistry 2e, PubChem |
| radiocarbon | "A guide to radiocarbon units and calculations", the vignette of the R package rice |
| two_groups | Wikipedia (Student's t-test), pages of the R package effectsize, a public worked example with Student's sleep data |

An AI agent opened these sources. No person has checked them yet, and the tables say so in the column `opened_by`.

**Known methods.** The continued fraction in `examples/two_groups/two_groups.py` is Lentz's method for the incomplete beta function, a standard published method.
