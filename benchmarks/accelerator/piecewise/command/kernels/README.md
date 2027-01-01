# Reducing the work inside a Curve call

[Selection plan](PLAN.md) · [Curve 1.0.0](../README.md) · [24 methods](solvers) · [New applications](transfer) · [Edge cases](stress)

Use an already valid tree to measure the arithmetic in isolation, then start from JSON bytes to include conversion and validation. These experiments concern immutable trees and exact signed integer outputs. No method reuses an answer from an earlier call. The programs in this folder are research comparisons for trusted local data.

## Correctness

The build copies the released source into a temporary directory. It renames the entry point and replaces the last calculation with a call to the selected method. All other parsing and validation stay in place. No source file in the checkout is overwritten. Run in this directory with Go 1.23 or newer and Python 3.10 or newer.

```sh
work=$(mktemp -d)
python3 -IBS -bb build.py "$work/compare"
python3 -IBS -bb problems.py "$work/compare"
```

Each method must match the reference on 5,568 cases. The arithmetic test changes the returned integer after checking the answer to detect shared storage. It checks that the input tree still matches a separately decoded copy. The cut slice is private to each call. The program may sort it in place. Successful testing is evidence on these cases and cannot prove full correctness.

Problem generation, reference computations and result checks run outside the timing windows. See the [test driver](bench.go) and the [independent reference](../../model.py).
