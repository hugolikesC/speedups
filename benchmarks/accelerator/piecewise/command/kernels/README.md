# Reducing the work inside a Curve call

[Results](RESULTS.md) · [Selection plan](PLAN.md) · [Curve 1.0.0](../README.md) · [24 methods](solvers) · [New applications](transfer) · [Edge cases](stress)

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

## Reading the results

The [measurements](RESULTS.md) selected [CR](solvers/fast_CR.go). It visits the active branches at each interval boundary and represents their result as a polynomial. At a shared boundary it subtracts the coefficients on the right from those on the left. Adding the prefix of that difference avoids evaluating both neighbouring prefixes separately. It uses an integer scaling factor of 2,520 so every prefix coefficient through degree eight is integral. Coefficient bounds guard the smaller arithmetic. A large product can fall back to the original solver.

On 72 new jobs, the original arithmetic took 3.009× and 3.034× as long. Including JSON handling brought those ratios to 1.219× and 1.254×. There were seven losses in each checked pass. The new calculation made 50.5 heap allocations per arithmetic call on average, compared with 214.2 originally. Reading and checking the input added about 306 allocations for either method. These are functions in a running Go program, separate from [fresh process launches](../native/RESULTS.md).

## Reproduction

After running the build and checks above, verify the recorded timings or save a new set in separate files.

```sh
python3 -IBS -bb audit.py verify
python3.13 -IBS -bb audit.py measure --binary "$work/compare" --turn 1 --dest "$work/first.jsonl"
python3.15 -IBS -bb audit.py measure --binary "$work/compare" --turn 2 --dest "$work/second.jsonl"
python3.13 -IBS -bb audit.py measure --binary "$work/compare" --turn 0 --dest "$work/allocations.jsonl"
```

The build used Go 1.27.5. Python generated and verified the jobs. Go ran both timed scopes. An allocation count is the result of Go's `testing.AllocsPerRun` over 12 calls, which includes a separate warm-up call before counting. The measured timings do not use those allocation runs.
