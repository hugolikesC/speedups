# Exact dense top-k audit

Run these commands from the directory containing `dense.py`. The reference and its unit tests use only the Python 3.10+ standard library.

```sh
python3 -B -m unittest audit.test_oracle
python3 -B -m audit.check_dense
```

The second command checks the public `DenseIndex` interface. It always runs the Python backend and attempts both C layouts in both precision modes. Use `--python-only` to skip compilation or `--require-native` to fail if the C build or floating-point environment is unavailable.

## Reference contract

```python
from audit.oracle import rank, exact_dot, cosine_key, check_cases, stress_cases

tiny = 2.0**-149
q = [1.0, tiny]
rows = [[1.0, 0.0], [1.0, tiny], [1.0, 2*tiny]]
assert rank(q, rows, 2) == [2, 1]
assert rank(q, rows, 2, "cosine") == [1, 2]
assert check_cases(rank) == 17
assert check_cases(rank, stress_cases()) == 168
```

`rank(query, rows, k, metric="dot")` returns zero-based row IDs by decreasing exact score. Smaller IDs win exact ties, including a tie split by the cutoff. Select the metric explicitly when comparing with a backend whose default differs. A zero query or zero row has cosine score zero. Vectors must have a common positive dimension. Empty row sets are allowed. The query supplies their dimension. Integer `k` must be nonnegative and clips at the row count. The oracle validates all vectors even if `k=0`.

The reference accepts finite binary32 values, including both signed zeros and subnormals. For other real inputs `f32` converts through Python `float` and IEEE binary32 packing. The exact ordering concerns the resulting binary32 values. Overflow and nonfinite values are rejected. For exact control of rounding, pass representable binary32 values directly.

`fixture_cases()`, `cancellation_cases(dimensions=...)` and `parallel_cases(row_counts=...)` yield tuples `(name, query, rows, k, metric, expected_indices)`. `stress_cases()` combines the latter two families at their default sizes. To audit a different implementation, pass a callable `runner(query, rows, k, metric)` returning the ordered IDs to `check_cases(runner)` and `check_cases(runner, stress_cases())`. Treat the fixture inputs as read-only.

## Why the ranking is exact

For an unsigned fraction field `F` and raw exponent `E`, each finite binary32 magnitude equals `I · 2^-149`. Subnormals and zero use `I = F`. Normal values use `I = (2^23 + F) · 2^(E-1)`. Apply the sign to `I`. All subsequent operations in the oracle use unbounded integers or exact ratios.

Let `D` be the integer dot product of two such vectors and let `Q` and `R` be their integer squared norms. `exact_dot` returns `D / 2^298`. When both norms are positive, `cosine_key` returns the signed square of cosine,

```text
D · |D| / (Q · R).
```

The map `x ↦ x · |x|` is strictly increasing on the real line, including negative scores. This preserves ordering and equality without a square root. A zero norm implies `D=0` and the zero-score convention applies. The key is a comparison value. Use the original cosine for presentation.

The oracle stores all keys and performs a stable full sort. It is intended for small independent checks. The unit tests separately use `Fraction.from_float` and a sign-aware cross-product comparator. They check both metrics on all 49 queries against all 49 rows of a two-dimensional grid, deterministic raw binary32 patterns, curated expectations and parameterized cases.

## Numerical challenges

* The cancellation family embeds `(a,b,a)` and `(a,c·b,-a)` in different lanes. Their dot is `c·b²`. The cosine is proportional to `c / sqrt(2a² + c²b²)`, which strictly increases in `c`. For `a=2^50` and `b=c=1`, a sequential binary64 accumulator evaluates `2^100 + 1 - 2^100` as zero. The second family scale uses the largest finite binary32 value and the least positive subnormal.
* In the near-parallel family the query is `(a,0)` and the rows are `(±a,j·b)`. Increasing nonnegative `j` strictly decreases the positive cosine and strictly increases the negative cosine. At the default sizes all the distinct scores within each case round to the same signed unit in binary64. The last row wins and two preceding rows tie for second.
* The midpoint fixture distinguishes `1 + 2^-53` from `1 + 2^-53 + 2^-100`. The former rounds to one in binary64 and the latter rounds to the next larger number. Additional tests vary the exponent, parity and sign and exercise borrow propagation over many 30-bit digits.
* A cancellation case uses `a=2^-40` and `u=2^-63`. The difference `(a+u)(a+j·u) - a(a+(j+1)·u)` is `j·2^-126`. Another case uses the entire binary32 range to produce a nonzero cosine whose square underflows to zero in binary64. All key comparisons remain rational.

## Differential coverage

Each backend configuration receives 305 batches through `search_many` in both ID-only and scored modes. The suite checks 5,452 displayed scores per configuration. It alternates flat arrays and row iterators. It covers query counts 1, 4, 7 and 17, row panels with partial tails, dimensions on both sides of 4,096, range boundaries, duplicates, negative values and zero norms. The automatic native route must exercise the binary32 path, binary64 refinements and exact comparisons. Double mode must skip the binary32 pass.

IDs must agree exactly. Dot displays must match direct nearest-even conversion of the exact rational value to binary64. For cosine displays the tests require finite values in `[-1,1]` and relative error at most `2^-44` in the signed square, measured as a rational. An exact zero requires a displayed zero. This display check is a regression tolerance. It never enters the ordering test. These finite comparisons exercise specific paths and inputs. They establish neither exhaustive coverage nor a performance estimate.

Each native configuration receives 36 additional ID-only batches with block sizes 8, 16 and 24. The first block starts with zero vectors and ends in a row equal to the first query `(a,b)`. The final partial block starts with `(a,0)`, so its pivot wins the first visit. The earlier row must still win the ranking. It ties when `b=0` and strictly wins when `b` is tiny but nonzero. A middle block contains the opposite vector. Each batch must prune at least one block's worth of row visits while preserving the exact IDs for all seven queries.
