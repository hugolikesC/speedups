# Exact top-k vector search on a CPU

Find the best rows of a fixed numerical matrix for one query or a batch. There is no training, network access or external service. Every implementation uses ascending input row ID to break ties.

| Input | Use | Ranking |
|---|---|---|
| Dense real vectors | [DenseIndex](dense.py) | Exact dot or cosine order after binary32 conversion, even when displayed scores tie |
| Binary incidence vectors or integer masks | [BinaryIndex](binary/README.md) | Exact overlap or cosine order with packed bits |
| Sparse feature dictionaries | [SparseVectorIndex](sparse/README.md) | Exhaustive ordering under a specified scaled binary64 and `math.fsum` rule |
| Signed bytes or an exact power-of-two grid | [Int8Index](int8/README.md) | Exact integer dot products with widened accumulation |

Read the [benchmark summary](SUMMARY.md) for the main measured tradeoff and the [numerical proof](audit/Precision.md) for the dense filters.

For ordinary dense rows start with the default ungrouped scan. If nearby rows form compact groups, try `block_size=64` or `128` and check the skip count and total search time. Randomly ordered neighbors can erase this benefit. For sparse vectors, the frequency of the query features determines the work.

## Quick start

Run the examples and commands from the directory containing this README. Python 3.10+ suffices for the binary and sparse searches and the dense fallback. The optional native dense and signed-byte paths use a C11 compiler on a 64-bit POSIX host. No packages need installation. On macOS, the compiler needs the command-line tools and SDK.

~~~python
from dense import DenseIndex

rows = [[1, 0], [2, 0], [0, 0], [-1, 0], [0, 1]]
index = DenseIndex(rows)
assert index.search([1, 0], k=3) == [(0, 1.0), (1, 1.0), (2, 0.0)]
assert index.search([1, 0], k=2, metric="dot") == [(1, 2.0), (0, 1.0)]

ids, stats = index.search_many([[0, 1], [1, 0]], k=2, ids_only=True,
                               with_stats=True)
assert ids == [[4, 0], [0, 1]]
print(stats)
~~~

The row iterable is consumed once. An empty iterable needs a positive `dimension`. A flat row-major array can reduce construction overhead.

~~~python
from array import array
from dense import DenseIndex

values = array("f", [1, 2, 3, 4, 5, 6])
index = DenseIndex.from_flat(values, dimension=3, metric="dot")
assert index.search([2, -1, 1], 1) == [(1, 9.0)]
~~~

Use `backend="native"` to require native code. The first native construction in a process builds and loads a temporary shared library. Reuse the index to amortize that cost. `backend="auto"` falls back to exact Python integer arithmetic if the build is unavailable. `backend="python"` skips compilation. The signed-byte package has its own build and requires native support.

## What the dense implementation does

1. [The binding](dense.py) copies the matrix into one contiguous float buffer. It stores one binary64 norm per row. `layout="packed"` interleaves panels of eight rows. `layout="rows"` preserves row-major order. Both layouts support either metric on every call.
2. [The kernels](panels.h) use arm64 NEON multiply-adds on supported builds and ordinary C loops elsewhere. Packed scans share each matrix load across four independent queries. Leftover queries and the last partial panel are supported. The row baseline uses a separate 16-lane reduction on the same inputs.
3. [The selector](kernel.c) maintains a size-`k` heap. A packed panel can bypass the heap when all eight computed scores are safely below its cutoff. The heap accepts a floating-point comparison only when the error bounds separate the scores. Overlaps trigger binary64 refinement and ultimately [exact integer arithmetic](exact.h). A refined entry retains its tighter bound in the heap. The code never builds a matrix of all pair scores.
4. Optional [block bounds](bounds.h) save work on ordered groups. The first row is a pivot. The index stores the largest distance to it in raw coordinates and in normalized coordinates, with zero vectors mapped to zero. Each query visits the block with the best estimated pivot score first. A whole block can be discarded only when its conservative upper bound is **strictly below** the current kth lower bound. This preserves earlier IDs even if a later pivot is visited first.

The raw dot bound is $p\cdot q + \lVert q\rVert R$, where $p$ is a pivot and $R$ a radius for its rows. For cosine use the normalized pivot and normalized radius with the normalized query. Both follow from Cauchy–Schwarz. The implementation includes rounding allowances for the pivot, norms and radii. A broad bound simply causes extra scans. Grouping processes one query at a time, so it also gives up four-query reuse. Setting `block_size=0` disables grouping, the default. Positive sizes must be multiples of eight. The Python fallback always runs a full scan.

## Precision and ties

Input values are converted through Python real numbers to finite IEEE binary32 coordinates. Supply inputs unchanged during construction. Later input changes do not affect the index. Nonfinite values, unequal dimensions, negative cutoffs and invalid metrics are rejected. `k` clips to the number of rows. A cosine with either vector zero is defined as zero. Dimensions and row counts fit in unsigned 32 bits.

A binary32 coordinate is an integer in units of $2^{-149}$. Each exact dot product is therefore an integer in units of $2^{-298}$. Twenty base-$2^{30}$ limbs suffice even for the maximum supported dimension. If two nonzero cosines have the same sign, compare their squared dot products cross-multiplied by the opposite row's squared norm, reversing the result for two negative scores. The common query norm cancels. This resolves cases where even binary64 dot products would tie or cancel incorrectly.

The automatic first filter uses binary32 only for dimensions through 4,096 and nonzero coordinate magnitudes in $[2^{-40},2^{40})$. The index and query tile both have to pass this test. The option `precision="double"` always starts in binary64. Both modes rank identically. Binary32 and binary64 scores in the heap are temporary estimates. The returned dot scores are rounded to nearest-even binary64 from exact sums. Cosine displays use binary64 norms and division and are approximate. Rely on the returned order when values display alike. Passing `ids_only=True` skips the final score conversions.

For example the following input defeats a naive binary64 running sum.

~~~python
from dense import DenseIndex

a = 2.0**80
idx = DenseIndex([[0, 0, 0], [a, 1, -a]], metric="dot")
assert idx.search([1, 1, 1], k=2) == [(1, 1.0), (0, 0.0)]
~~~

## Resource costs

With $n$ rows and dimension $d$, the packed native index uses $4d\cdot8\lceil n/8\rceil+8n$ logical buffer bytes. The row layout uses $4dn+8n$. Grouping adds $(4d+16)\lceil n/b\rceil$ for block size $b$. `nbytes` reports these buffer sizes, excluding Python object overhead and allocator slack. A dense scan uses at most four heaps of $k$ entries, a small fixed panel, and a binding batch of up to 16 query vectors. Grouping uses one heap and one binary64 upper bound per block. The returned lists require storage proportional to the number of hits. Streaming the constructor avoids a second full matrix for input packing.

The full scan evaluates $nd$ input products per nonzero query in its first pass, plus padded lanes, with $O(n\log(k+1))$ heap comparisons in the worst case. Near ties can require $O(d)$ extra operations per comparison. Grouped scans add a pivot pass and may still visit every row. The independent [small exact oracle](audit/README.md) is intended for testing. It sorts all rows using signed rational squared cosines.

## Reproduction

~~~sh
python3 -B check.py --require-native
python3 -B bench.py --reference
python3 -B bench.py --metric dot --ids-only
python3 -B bench.py --all
~~~

Without a compiler use

~~~sh
python3 -B check.py --python-only
python3 -B bench.py --python-only --rows 64 --dimension 16 --queries 2 --repeat 3 --inner 1
~~~

[check.py](check.py) checks exact ties across a cutoff, negative order, zero vectors, subnormals, enormous cancellation, halfway rounding, incomplete panels, constructor chunk boundaries, multi-batch outputs, grouped traversal and validation. Unless `--dense-only` is selected it also calls the [binary](binary/check.py) and [sparse](sparse/check.py) tests, plus the [signed-byte](int8/run.py) tests on native runs. The other packages document their own separate measurements.

[bench.py](bench.py) reports build and query costs separately. It checks the complete rankings before timing each method. The comparison uses identical dyadic inputs and includes query conversion, selection and result creation. `rows64` is a binary64 row scan. `rows` uses the optimized row-major first filter. `panels` uses the packed scan. `grouped` adds the optional block bounds. The skipped percentage counts rows bypassed before computing their dot products. The filtered percentage counts rows whose products were computed but which bypassed scalar heap comparisons. Both percentages use all query–row pairs as the denominator. The reported grouped ratio uses the fastest measured ungrouped native scan. The optional independent Python baseline precomputes norms, scores rows with `sum(map(mul, ...))` and uses `heapq.nlargest`. It checks all query rankings and times the first query separately. It provides an ordinary floating-point comparison on these data and has no exact-ranking guarantee for arbitrary inputs.
