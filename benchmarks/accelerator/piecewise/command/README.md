# Speedups Curve

Compute an exact integer total from one JSON file or standard input. This research command starts a fresh process and requires no previous results. It implements the [piecewise formula language](../README.md) using a JSON pair with a length and an expression. Use JSON arrays for tuples.

```sh
CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off go build -trimpath -buildvcs=false -ldflags="-s -w" -o speedups-curve main.go
echo '[12,["if","<",0,1,-10,["*",2,"x"],25]]' | ./speedups-curve
python3 -IBS -bb reference.py
```

The example prints 140. It totals twice the index for indices zero through nine and 25 for each remaining position. Use trusted local data and Go 1.23 or later. The build requires only the standard library.

## What it computes

An index is a nonnegative integer below the requested length, which can be zero through 10¹⁵. An expression is an integer of magnitude at most 10⁶, the string `"x"` for the index, an arithmetic triple or a conditional array. Arithmetic triples begin with `"+"`, `"-"` or `"*"` and contain two expressions. A conditional takes the form `["if",test,a,b,c,yes,no]`. It compares a·x² + b·x + c with zero using one of `<`, `<=`, `==`, `!=`, `>=` and `>`. The coefficients are integers of magnitude at most 10³⁰. Both arms are expressions. Use JSON integer literals without decimal points or exponents. The command checks all branches even for an empty range.

The input limit is 65,536 bytes. The tree may have up to 95 nodes, depth 24 and polynomial degree eight. Each conditional is a node with two children. Products add degrees. Other branches take the larger degree. Invalid inputs exit with status two.

## Why it can skip positions

The sign of every comparison is constant between successive cuts. To find them we split at both the nonpositive and strictly negative parts of every quadratic, treating an integral zero separately. The implementation uses integer square roots and exact division for the bounds. It then evaluates up to nine points per interval. The successive forward differences are the coefficients in the binomial basis. Summing one basis function over a width w replaces the coefficient's weight with the next binomial coefficient of w. Every step uses arbitrary precision integers.

The [Go tests](main_test.go) include 19,950 sign and endpoint comparisons against individual evaluation. The [reference check](reference.py) adds 1,296 examples compared with binary searches over monotone sections and the released Python implementation. It includes [48 new formulas](cases) at 200,000 and 10¹⁵ positions.
