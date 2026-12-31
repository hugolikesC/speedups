# Read and sum an ordinary conditional expression

[Interface and grammar](../../../docs/conditional.md) · [Typed solver study](../piecewise/README.md)

An application provides a string such as `sum((x+1 if a*x*x+b*x+c<0 else 2) for x in range(n))` and a dictionary of integer parameters. The public method reads and checks this restricted syntax, then computes the exact sum. No code in the string is executed. The [implementation](../../../speedups/_conditional.py) was fixed at [the release source](https://github.com/hugolikesC/speedups/commit/cdfeb9f47e436c0b51c556b76bc3bbd15b2a363c). The [input commitment](RESERVED.txt) covers 24 applications before examining their sources for the study. The public method remains fixed throughout.

[Recorded timings](RESULTS.md) · [Short report](SUMMARY.md) · [Audit](audit.py)

## Comparisons

A is the complete checked `Accelerator.conditional_sum` method with a fresh engine. D is a literal Python sum from the application. X uses an independent application-specific solver. Both know the formula and read only the parameters. T uses `piecewise_sum` with the expression already prepared. M uses the same public expression reader and an independent method based on bisection and finite differences. The timer includes local setup, input checking where applicable, processing and producing one exact result. Inputs are in memory, with module imports, file access, interpreter launch and answer verification excluded.

Use n = 8, 4,096, 200,000 and 10¹⁵ for all applications and 615793 plus the application number as the seed. Omit D at 10¹⁵. A, M, T and X must agree on every job, and D on every feasible size. Measure each method once per shuffled block in five blocks. Reverse both the job order and the complete method order for a second pass, switching from CPython 3.13 to 3.15 on the same Apple Silicon Mac. This gives 4,560 timed calculations.

Separately compare the public reader with 12 readers designed only for valid inputs. Check each of the 96 development boundary expressions and each timed application by structure. Time all 13 readers three times on each of 96 application jobs per pass. This gives 7,488 additional reads. Each call returns the full unmodified expression tree. The public reader also has 192 negative tests with 48 corrected examples. Valid-input readers have a narrower contract and will not replace the public reader on timing evidence alone.

Divide the sum of per-job medians of each rival by the sum of A medians on the same jobs. Record individual losses. The target for each comparison is a factor of at least two in both passes and no individual loss above 10%. Publish each size separately. Ratios against a loop over 200,000 positions do not predict performance on short inputs or arbitrary Python programs.

## Repeat or verify

In a trusted checkout at the recorded implementation, run these commands inside this directory. Verification does not run a timer. To collect new measurements, use the last two commands with new output paths.

```sh
python3 -IBS -bb launch.py
python3 -IBS -bb audit.py verify --inputs
python3.13 -IBS -bb launch.py 1 local-first.jsonl
python3.15 -IBS -bb launch.py 2 local-second.jsonl
```
