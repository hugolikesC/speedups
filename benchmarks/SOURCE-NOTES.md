# Earlier prototypes and how to check them

These 349 source and documentation files complete parts of earlier experiments that were present in the research workspace. The table counts the files added to each directory in this archive. Other parts of those directories were already public. No benchmark ranking, timed result or installed implementation changed as a result of these checks.

| Files | Experiment | What we checked here |
| ---: | --- | --- |
| 144 | [Reading nested sums](accelerator/range-sums/READERS.md) | 24 reader suites, 24 example suites and a separate comparison of every reader with every example |
| 1 | [Step registry](accelerator/step-command/registry.py) | Regeneration of the existing Go source in a temporary directory |
| 6 | [Decision policies](decisions/policies) | Two implementations, A and C, with their supplied tests |
| 5 | [Native application study](general/applications/native) | Synthetic input checks, setup accounting and replay |
| 110 | [Finite-state event histories](general/convergence/next) | Synthetic study checks and the supplied C checks for 33 implementations |
| 3 | [Changes to a prefix](general/improvements/BC) | Comparison with the earlier program and competitor |
| 3 | [Word counts](general/wordcounts/transfer/entries/C) | Boundary and single-entry examples |
| 8 | [Literal prefixes in regular expressions](guarded/auto) | Synthetic trial, record checks and rejection tests |
| 69 | [Reusable intervals](intervals/next) | 15 candidate suites with the reference and 12 review programs using A as a common example |

## Reproduce the archive checks

Use a trusted checkout with CPython 3.13, a C11 compiler available as `cc` and the Go formatter `gofmt` on the path. From the repository root run

```sh
python3.13 -IBS -bb tools/check_earlier.py
```

The [driver](../tools/check_earlier.py) runs 82 Python test programs as separate processes, checks the range readers together, regenerates the step registry and compares the result byte for byte with the published version. It builds and runs each pair of C sources in turn. The generated registry and executables live in a temporary directory. A failing command stops the check.

These tests passed on one Apple Silicon Mac. The additional cross-check of range readers also passed on CPython 3.10, 3.11, 3.12, 3.14 and 3.15. Each C implementation ran its own supplied examples. A full common differential test and review would still be needed before admitting those implementations to a timed comparison. The interval reviews here exercise a single shared candidate. They do not compare every possible pairing.

The plans in these directories describe further experiments. Some require separate development and confirmation inputs. This check only exercises examples and test fixtures. It does not select a winner, open a new confirmation set or measure production performance. For measured results, see the [benchmark index](README.md).
