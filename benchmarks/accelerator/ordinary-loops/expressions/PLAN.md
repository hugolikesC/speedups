# Generator sums and running quantities in ordinary functions

This follow-up asks if we can remove two common barriers to recognising a long arithmetic sum. A function may return a sum of a generator directly. Or it may update one or two running quantities by fixed steps before or after adding a charge. The proposed wrapper must compute the original result on the first call. Unsupported code must retain the original behaviour.

The 24 new [application functions](applications) were written from a description of the target shapes before the implementation. They represent achievable coverage on deliberately chosen examples. Also use 24 independent sets of [compatibility tests](cases) including unsuitable code, negative values, keyword calls, invalid arguments and observable state. Retain the previous 24 [broader tasks](../broader/applications) as a separate check on coverage. Do not pool the two sets.

## Correctness before timing

- Compare the original, the accelerated callable and each application’s independent check for empty, singleton and modest sizes with several fixed inputs. Compare original and wrapped outcomes on all compatibility tests. Check results and exact types, exception classes and any mutation of ordinary argument containers.
- Cover negative or empty ranges, step direction, order of state changes, changing defaults, unsupported syntax and shadowed builtins. Require identical behaviour on tests. Leave unrecognised cases on the original function. Check very long ranges only with an independent derivation and a confirmed shortcut.
- Keep methods that miss the shortcut in the timing set. Publish their counts by size. Do not claim coverage of general Python.

## First use

For one-dimensional operations use 8, 200,000 and 1,000,000 iterations. Use 3 × 4, 640 × 480 and 1,600 × 1,200 for grids. Compare the plain function with importing the wrapper, wrapping and calling it once in a fresh Python process. Also time creating the wrapper and calling once in an interpreter where imports are available. Include input handling, interpreter work and exit in the fresh process times. Run one launch per method and application in each of three shuffled blocks, then repeat with order reversed and a second input seed. Report the sum of per-job medians, job wins and losses and the worst individual ratio. Use CPython 3.13 and 3.15 with prepared and empty bytecode directories for launches. Require 1.10× in both passes per environment for a gain. Distinguish the two source patterns, small-input costs and any unsupported cases. File pages may be warm. Exclude installation, fixture generation and independent result checks.
