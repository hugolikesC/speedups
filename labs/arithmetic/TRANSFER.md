# Transfer test for low product bits

Run beside `modular.py` with Python 3.10+ and the standard library.

```sh
python3 -B transfer.py --check
python3 -B transfer.py > repeat.csv
python3 -B transfer.py --raw > run.csv
```

```python
from transfer import decide
assert decide(5, (3, 2, 4), 4, 4) == [False, True, True]
assert decide((5, -5, 7), (3, 2, 4), 4, 4) == [False, True, True]
```

`decide(xs, ys, n, t)` compares the distance of each signed product to the nearest multiple of `2**n` against `t`, accepting equality. Pass plain integers and equal-length lists or tuples, or one integer for all of `xs`. Use nonnegative `n` and sizes that fit memory. There is no persistent state. Timing depends on the values. In particular, taking the magnitude of a negative Python integer can copy its digits.

## Exactness

Write M = 2^n, H = M/2 and D for distance to a multiple of M. For 0 < t ≤ H set g = min(t, H − t + 1). At k < n the distance to a multiple of 2^k bounds both D and H − D from below. If that distance reaches g, the answer is true exactly when g = t. The extra one keeps equality on the true side.

Suppose g ≤ 2^(k−1) and the low product vanishes. Every positive distance to a multiple or midpoint is then at least 2^k. For nonzero factors, add their counts of trailing zero bits. A total of n−1 means the midpoint. A larger total means a multiple of M. For shared nonzero x divisible by 2^k, removing its trailing zeros leaves an odd multiplier. Modulo the remaining power of two, this permutes residues and fixes zero and the midpoint. A short mask on y can therefore suffice for the whole batch.

## Reading transfer.csv

Each row gives one method and six CPU timings in ns per decision. The default command groups the six medians per workload. `transfer-repeat.csv` contains a second run in that format. The recorded run used CPython 3.15.0 on arm64 macOS. Each workload shuffles method order once, then rotates through all six starting positions. One calibration sets 1 to 128 passes per sample, aiming for 0.2 ms or a single longer pass. Each pass includes dispatch, masks, fallback and output lists. The harness checks each method's last pass per round outside timing against signed products rounded to the nearest multiple. Repeated passes use identical values.

- `native` uses the signed product, one mask and a pair of comparisons. Varying inputs use `map(operator.mul, xs, ys)`. `band` and `lab` call the existing threshold functions without and with low screening. Both go direct below 4096 bits.
- `one64` and `one128` try a single width capped at n−1. `rule` selects a width and can retry. Unresolved probes use direct arithmetic below 4096 bits and the band from 4096 bits. If the goal exceeds half the probe modulus, the rule can use the lab's wider screen from 4096 bits.
- `hit64`, `extra128` and `zero` count disjoint opportunities, independent of dispatch. They count a first certificate, an additional wider certificate and an eligible zero low residue left over. A zero low residue can still give a nonzero full distance.
- `shared` uses rows of an 8×8 grid. `fresh` uses cyclic diagonals. Both process the same 64 pairs. `single` sends one grid pair per call. The 12-pair `anchor` reproduces the original full benchmark inputs. These fixtures are already resident.
- `stream` includes seeded input generation. Each round draws 64 new pairs with either eight or 64 coefficients. Counts cover 384 pairs. Within a mode all methods regenerate the same data. Across modes the values and generation costs differ.

For n ≥ 64 the small and near-half thresholds are 2^47 + 39 and H − 2^34. Smaller widths use 2^(n/2−1) + 1 and H − 2^(n/2−1). The middle threshold is floor(H/3). The partial and wide cases use 2^62 and 2^(n/8).

Other controls use the small threshold. The miss cases fix the product of absolute values at 1 modulo 2^64 or 2^128. The inverse grid makes diagonal distances exactly 1. Aligned inputs shift 53-bit significands left by n−53, making every full distance zero. Skinny inputs use 16-bit coefficients.

The repeat measured 207× for `band / lab` on the anchor, versus 200× in the raw run. At 512 bits with varying coefficients, `native / rule` was 2.61× in both runs for the small threshold. For forced 128-bit misses it was 0.62× and 0.57×. Use the two runs to gauge variability, especially on short probes.
