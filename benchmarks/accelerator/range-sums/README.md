# Sums over nested integer ranges

A sequence editor wants to audition every contiguous segment in a recording with n equal blocks. Each possible end position has a different number of possible starts. For a trillion blocks there are 500,000,000,000,500,000,000,000 valid windows. The [workload](applications/BT/README.md) adds a fixed pause and the playback length of every window. Can we get the total exactly without visiting every pair?

[What changed](SUMMARY.md) · [Arithmetic](RESULTS.md) · [3,600 complete commands](LAUNCH.md) · [Python interface](../../../docs/range-sums.md) · [Two references](model.py) · [Common checks](check.py) · [Reading expressions](READERS.md) · [Development](screen.py) · [Confirmation](confirm.py)

## A restricted but useful family

The inputs are a tuple of loop bounds and an integer expression. There are one to five loops. Every loop starts at zero and advances by one. Its exclusive stop is a nonnegative integer constant plus a sum of earlier loop indices times nonnegative integer coefficients. For example, `((n,), (1, 1))` gives `range(n)` and then `range(1+i)`. A constant can be at most 10¹⁵. Coefficients of earlier coordinates can be at most eight. The resulting stops are always nonnegative, including zero.

The expression is a signed integer of magnitude at most a million, an index `("var", i)` or a binary tuple with an operator from `+`, `-` and `*` and two expression children. There are at most 63 nodes and depth 24. The total polynomial degree plus the number of loops is at most ten. Multiplication adds degrees. Addition and subtraction take the larger degree, ignoring any cancellation. Only one total is required.

These limits make work depend on the formula and dimension as well as integer size. They exclude early termination, rounding, arbitrary conditions and general variable-length data lookups. A proof for the rule generating the values is essential. A small sample of an unknown sequence would not justify a polynomial extrapolation.

## Two ways to check the result

Write the expression as a polynomial in the innermost variable. For a nonnegative stop b, the sum of integer powers from zero to b−1 is a polynomial in b. To see this, sum the identity for the difference between consecutive powers of degree k+1. Everything on the left cancels except the final power of b. On the right the highest term is k+1 times the desired sum of powers of degree k. Subtract lower power sums and divide by k+1. Substituting an affine stop and repeating eliminates one loop at a time. The [reference](model.py) keeps fractions exact.

The applications use a common outer size with at most three loops. Holding the formula fixed and replacing the shared size with an integer parameter gives a polynomial whose degree is no larger than expression degree plus loop count. A second reference evaluates very small sizes with literal enumeration and uses Newton forward differences to recover the value at the desired size. Neither reference rounds to floating point. Short jobs also have a direct check.

## Fixed study design

Screen 24 general Python candidates using only 24 familiar applications. At outer sizes 4, 64, 200 and 10¹², run three shuffled blocks of all 24 candidates on CPython 3.13. The 6,912 development calls give one median per candidate and job. Order by sum of medians and then name. Select the first two before opening 24 other applications, which use the same contract. Verify these files against their recorded manifest before integration.

Use four scales in the comparison. All jobs share an outer size of four for short cases and a trillion for extreme ones. For two loops, use 192 and 2,400 at the intervening sizes. For three loops, use 40 and 192. The actual number of terms depends on the stops. Use fresh seeds on the familiar applications.

* A and B are the first two screen choices.
* M uses symbolic power sums with rational coefficients.
* D runs the application’s actual Python loops at the first three scales only.
* X uses hand-derived arithmetic for each familiar problem only.

Use five interleaved blocks for each of 192 jobs, including both application sets. Repeat with reversed job and within-job orders on CPython 3.15. Each call starts after import, with immutable bounds and expression already available. The timer includes all local planning through the production of one integer. Input generation, validation and checking the answer are outside. The 8,160 confirmation calls must all agree with both exact calculations.

For each rival and scale report sums of per-job medians, wins and losses, and the lowest individual speed ratio. The rule for a consistent gain is at least twofold in total at that scale in both passes without a loss above 10% on any job. Report this separately for each rival on the appropriate set. The larger term counts are mathematical counts of positions. They cannot be read as speed ratios against unmeasured loops.

## Reproduce

Use a trusted checkout from this directory after the full source folders and development records are available. New output paths are required.

```sh
out=$(mktemp -d)
python3.13 -IBS -bb check.py --extra
python3.13 -IBS -bb screen.py "$out/local.jsonl" --measure
python3.15 -IBS -bb screen.py measurements/screen.jsonl --inputs
python3.13 -IBS -bb check.py --extra --folder new
python3.13 -IBS -bb confirm.py 1 "$out/one.jsonl"
python3.15 -IBS -bb confirm.py 2 "$out/two.jsonl"
```

The final two commands use the original development ranking to hold selection constant.
