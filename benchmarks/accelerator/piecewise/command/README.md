# Speedups Curve

[Download](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.0.0) · [Examples](RELEASE.md) · [Short report](SUMMARY.md) · [Launch study](RESULTS.md)

For the newer batch mode and Go library, see [Curve 1.1.0](../../first-command/fast-curve/README.md). This directory preserves the 1.0.0 program used as a control.

Compute an exact integer total from one JSON file or standard input. This research command starts a fresh process and requires no previous results. It implements the [piecewise formula language](../README.md) using a JSON pair with a length and an expression. Use JSON arrays for tuples.

```sh
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -trimpath -buildvcs=false -ldflags="-s -w" -o speedups-curve main.go
echo '[12,["if","<",0,1,-10,["*",2,"x"],25]]' | ./speedups-curve
python3 -IBS -bb reference.py
```

The example prints 140. It totals twice the index for indices zero through nine and 25 for each remaining position. Use trusted local data and Go 1.23 or later. The build requires only the standard library.

A separate [comparison of 24 calculation methods](kernels/README.md) includes exact checks, heap allocations and the cost of reading a JSON input in memory.

## Measurements and reproduction

The [1,728 fresh launches](RESULTS.md) compared 96 distinct jobs against the Python 0.28.0 calculation. Curve won all 96 per pass. The mean of the individual medians went from 45.017 to 11.285 milliseconds, then from 43.530 to 12.765 milliseconds. Those are factors of 3.989 and 3.410 for these jobs. They include the interpreter costs of the Python commands. A [matched native comparison](native/RESULTS.md) found that Curve took 1.5% and 2.0% longer overall than formulas written for the individual applications.

The 24 [existing applications](../applications) run at lengths 8 and 200,000 using seed 430371 plus the zero-based roster position. Each also has a [tailored Python formula](../specialists) and a direct Python loop. The [new examples](cases) supply 48 additional jobs using the same language. They were designed to challenge exact arithmetic. None requires looping over a quadrillion positions. All tools read the same input bytes for each job, prepared before the clock starts. The original Python implementation and the native command both check the entire formula. The application routines already know which inputs they accept.

The build used Go 1.27.5 and the flags above. The two Python versions were 3.13.18 and 3.15.3 on the same Apple Silicon Mac. Run these commands from this directory.

```sh
python3 -IBS -bb examples.py ./speedups-curve
python3 -IBS -bb limits.py ./speedups-curve
python3 -IBS -bb audit.py verify
python3.13 -IBS -bb audit.py measure --turn 1 --binary ./speedups-curve --dest local-1.jsonl
python3.15 -IBS -bb audit.py measure --turn 2 --binary ./speedups-curve --dest local-2.jsonl
```

The verifier regenerates the inputs, checks both schedules and the matching binary hashes, and rebuilds the table from the saved timings. The measurements check the answer from each process before keeping its time. For an optional rebuild of the [macOS archive](RELEASE.md), run `python3.13 -IBS package.py ./speedups-curve dist /path/to/go/LICENSE` with the exact measured executable and the Go distribution's license file.

## What it computes

An index is a nonnegative integer below the requested length, which can be zero through 10¹⁵. An expression is an integer of magnitude at most 10⁶, the string `"x"` for the index, an arithmetic triple or a conditional array. Arithmetic triples begin with `"+"`, `"-"` or `"*"` and contain two expressions. A conditional takes the form `["if",test,a,b,c,yes,no]`. It compares a·x² + b·x + c with zero using one of `<`, `<=`, `==`, `!=`, `>=` and `>`. The coefficients are integers of magnitude at most 10³⁰. Both arms are expressions. Use JSON integer literals without decimal points or exponents. The command checks all branches even for an empty range.

The input limit is 65,536 bytes. The tree may have up to 95 nodes, depth 24 and polynomial degree eight. Each conditional is a node with two children. Products add degrees. Other branches take the larger degree. Invalid inputs exit with status two.

## Why it can skip positions

The sign of every comparison is constant between successive cuts. To find them we split at both the nonpositive and strictly negative parts of every quadratic, treating an integral zero separately. The implementation uses integer square roots and exact division for the bounds. It then evaluates up to nine points per interval. The successive forward differences are the coefficients in the binomial basis. Summing one basis function over a width w replaces the coefficient's weight with the next binomial coefficient of w. Every step uses arbitrary precision integers.

The [Go tests](main_test.go) include 19,950 sign and endpoint comparisons against individual evaluation. The [reference check](reference.py) adds 1,296 examples compared with binary searches over monotone sections and the released Python implementation. It includes [48 new formulas](cases) at 200,000 and 10¹⁵ positions.
