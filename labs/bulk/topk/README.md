# Exact weighted top-k for Boolean records

A record is a nonnegative integer whose bit j indicates whether field j is present. Assign a signed integer weight to each field. A row scores the sum of its present weights. Rank eligible rows by descending score, breaking ties by ascending zero-based row number. The result can include all ties at the boundary. All arithmetic uses Python integers.

The [single-file implementation](topk.py), [checks](check.py) and [benchmark](bench.py) require Python 3.10 or later and only the standard library. Every example uses synthetic records.

The useful case is **many weight vectors over the same records**. In the [sample run](sample.tsv), finding eight winners under 64 distinct weight vectors took **4.29 ms including preparation** for 4,096 rows with 3,063 eligible. The fastest specialized comparison took 6.35 ms with its preparation already complete. For only eight vectors, the same comparison won in 0.83 ms versus 2.37 ms.

## Try it

Run in this directory.

~~~sh
python3 -B topk.py <<'JSON'
{"rows":[5,6,0,1,3,7,1],"weights":[4,-5,7],"k":2,"eligible":126,"ties":true}
JSON
python3 -B check.py
python3 -B bench.py
~~~

The example prints `[[5,6],[3,4],[6,4]]`. Each pair is a row number and score. Row 0 has score 11 but is excluded by the mask. Row 5 has score 6. Rows 3 and 6 both score 4 and share the cutoff. Omitting `ties` returns just rows 5 and 3. Omitting `eligible` includes all rows.

The input has one weight per field, and bit zero is the first field. Bit i of an eligibility mask admits row i. Row bits beyond the supplied field count and eligibility bits beyond the last row are errors. Use a nonnegative integer k. A zero k or empty eligibility returns an empty result. A k larger than the eligible count returns every eligible row.

## Reuse data

The following example runs beside the implementation. From the distribution parent import the same names with `from bulk.topk import FixedSubset, Records`. The checks and timings are also available there through `python3 -B -m bulk.topk.check` and `python3 -B -m bulk.topk.bench`.

~~~python
from topk import FixedSubset, Records

rows = [5, 6, 0, 1, 3, 7, 1]
weights = [4, -5, 7]

records = Records.from_rows(rows, 3)
scores = records.weigh(weights)
assert scores.score(0) == 11
assert scores.topk(2, 126) == [(5, 6), (3, 4)]
assert scores.topk(2, 126, ties=True) == [(5, 6), (3, 4), (6, 4)]

cut = scores.cut(2, 126)
assert (cut.score, cut.above, cut.tied, cut.selected) == (4, 32, 72, 40)
assert (cut.above | cut.tied) == 104

pool = FixedSubset(rows, 3, 126)
assert pool.topk(weights, 2) == scores.topk(2, 126)
assert pool.topk([-7, 2, 1], 1) == [(1, 3)]

ranked = scores.ranked()
assert ranked.cut(2, 126) == cut
assert ranked.topk(1) == [(0, 11)]
~~~

* Use `Records.from_rows(rows, width)` once. Call `weigh` for each new weight vector. If the data already consists of column masks, use `Records(row_count, columns)` directly. Bit i of column j is field j of row i.
* Use `FixedSubset` when the eligible rows stay fixed. It preserves original row numbers. It prepares its representation lazily and can switch representations as the weights change.
* Use `scores.cut(k, eligible)` for a mask result. It returns the cutoff score, every row strictly above that score, every row tied at that score, and the stable selection of up to k rows. When nothing is selected the score is `None` and every returned mask is zero.
* When scores stay fixed, `scores.ranked()` stores the distinct score groups for later masks. Its first nonempty `cut` also builds cumulative masks. This can be expensive when every score is distinct. A preordered row scan is often faster for short lists of winners under dense filters.

## Why the calculations are exact

### Transposition and signed addition

The row loader pads both dimensions to powers of two of at least eight. The binary position of a bit in the packed matrix consists of its row digits followed by its column digits. To swap position digits i and j with i < j, take all source positions with digit i set and digit j clear. Their partners are exactly 2ʲ − 2ⁱ positions higher. XOR the packed data with the shifted copy and mask the differences to those source positions. XOR the differences into both partners. Each distinct pair exchanges its bits, and equal pairs and all other positions stay unchanged. Repeating these swaps moves the row digits to the low end of the position. The output is the exact transpose with zero padding removed.

For a Boolean field x with negative weight −a, use −a·x = −a + a·(1−x). Complement the column inside the existing row mask and keep the constant in a signed offset. A column constant across all rows can be folded into the offset immediately. Each remaining positive weight contributes its column once to every set power of two in that weight.

For three column masks of the same value, take `p = a ^ b`. Their sum mask is `p ^ c` and their carry mask is `(a & b) | (p & c)`. On each row, these are the parity and majority of three bits, so the original contribution equals the sum mask plus twice the carry mask. With two masks use XOR and AND. Processing buckets from low to high therefore leaves one exact plane per occupied value, with no interaction between rows. Empty powers can be skipped, including large gaps between bits of integer weights.

### Ranking and ties

Two rows with different scores have a highest plane where they disagree. That plane outweighs all lower powers combined. A descending traversal visits the higher branch first and produces equal-score groups in strict descending score order. The least set row bit is always the lowest remaining row number, giving a stable tie order.

For a cutoff, maintain a current candidate mask and the required rank inside it. If the high branch contains enough rows, the boundary lies there. Otherwise every row in that branch is strictly better than the eventual boundary. Add those rows to the better mask, subtract their count from the required rank and continue down the low branch. At the last plane the remaining rows are the complete boundary tie. Select the necessary lowest row numbers. For large ties a binary search by prefix popcount finds the last selected position. In a reusable ranking the cumulative masks are nested, so the count of eligible rows in them is monotone. Binary search gives precisely the first group reaching the requested rank.

### Compact fixed subsets

For at most 512 eligible rows and total absolute weight at most 255, `FixedSubset` uses base-256 digits, one per eligible row. The size threshold is a cost heuristic. The weight condition is an exact range check. Let L be the sum of negative weights and U the sum of positive weights. Every score s satisfies 0 ≤ s−L ≤ U−L ≤ 255. If Cⱼ contains field j in the low bit of each byte, the integer

    sum(weight[j] * C[j]) - L * sum(256**i)

has byte i exactly equal to the score of eligible row i minus L. Temporary negative values are safe because the entire sum uses signed integers of arbitrary precision. Descending byte values and left-to-right matches give the same stable order. Wider weights and larger subsets use the general bit planes.

### Costs and limits

With N rows and F fields, a dense column occupies N bits of payload. Transposition uses O(log N + log F) exchanges over the padded matrix for positive dimensions. Write P for the total popcount of absolute weights. Full adders consume three masks and produce two. A half-adder finishes one level. The number of mask reductions is O(P), plus bucket management and integer operations on the weight values. Each mask operation can touch the entire row mask. If B nonconstant planes remain, a boundary query needs B splits plus tie selection. Producing an ordered list visits as many score groups as required and also pays for each emitted row.

For D distinct scores, the optional group index and its cumulative masks each use up to O(DN) bits plus Python object overhead. In the all-distinct case this is quadratic in rows. The cumulative lookup needs O(log D) masked popcounts plus tie selection. For large D or just a few queries, use the direct `cut`. The implementation makes no assumption that a large integer operation has constant cost.

## Evidence

The checker compares a literal sum of present weights and an independent stable sort with the ordered lists, inclusive ties, direct cutoff masks and indexed cutoff masks. It covers all eight three-bit records with every weight vector from {−2, 0, 3}³, every eligibility subset and five k values. Additional cases probe empty inputs, padding boundaries, unequal dimensions, sparse integers with bits through position 510, constant negative scores, oversized k and invalid input. The sample passed **35,779** rank, tie and boundary comparisons, **297** matrix comparisons and **2,352** fixed-subset comparisons. The latter exercise both sides of 512 rows and the score range boundary 255 versus 256.

The benchmark uses deterministic seeds, 24 Boolean fields, eight signed weight vectors with entries from −7 through 7 for normal trials, and rotating-order medians of five process CPU trials after warm-up. Each method is checked against direct arithmetic and sorting before timing. Timed queries return actual ordered row and score pairs except for the explicitly separate mask experiment. No file input or output is timed. The sample used CPython 3.15.3 on arm64. Small timing differences can change under load.

### Varying weights

The three optimized comparisons prefilter eligible rows. One uses three byte lookup tables and a heap, another uses three weighted popcounts per row and a heap, and the third uses packed byte arithmetic specialized to the known score bound. The specialized byte calculation is also the basis of the small-pool path. All preparation is excluded in this first table. Times are microseconds per top-eight query.

| Rows | Eligible | Lookup | Popcounts | Packed bytes | Planes | Fixed subset |
|---:|---:|---:|---:|---:|---:|---:|
| 64 | 48 | 30.59 | 19.88 | 5.84 | 22.97 | 5.97 |
| 256 | 186 | 56.84 | 40.25 | 10.25 | 22.59 | 10.06 |
| 1,024 | 782 | 142.50 | 117.38 | 29.75 | 25.25 | 26.25 |
| 4,096 | 3,063 | 404.38 | 461.75 | 105.13 | 52.00 | 53.13 |

For the 4,096-row top-eight query the planes achieved 2.02× the throughput of the best comparison. For the top row alone the fixed subset took 32.00 µs versus 97.88 µs, a 3.06× ratio. With 64 rows the specialized packed-byte method led.

A separate sequence trial charged the complete preparation cost to both general methods. The specialized comparison retained its prebuilt columns. All 64 vectors in the long batch were distinct.

| Queries on 4,096 rows | Warm packed bytes | Cold planes | Cold fixed subset |
|---:|---:|---:|---:|
| 8 | 827 µs | 2,317 µs | 2,367 µs |
| 64 | 6,349 µs | 4,321 µs | 4,288 µs |

A single all-eligible top-eight request was slower with either general method at every tested size. At 4,096 rows the transpose alone cost 1,510 µs. The complete plane query cost 1,545 µs against 494 µs using direct weighted popcounts.

### Fixed weights and changing eligibility

The ordered-output comparisons give a sorted scan precomputed row bits and a heap prelisted eligible row numbers. Dense masks include roughly three quarters of rows and sparse masks roughly one in 64. At 4,096 rows the dense ordered scan cost 1.31 µs against 3.56 µs for the group index. On sparse masks the index cost 6.38 µs against 6.78 µs for the heap and 47.75 µs for the scan. In most of these ordered-output cases a conventional baseline led.

For unordered cutoff masks the comparison scans precomputed equal-score groups and uses the same stable tie extractor. The independent sort checks all four returned fields. At 1,024 rows, k = 256, and weights drawn between −2³⁰ and 2³⁰, the complete group scan took 41.53 µs, the direct plane cutoff took 5.06 µs and the warm indexed cutoff took 2.09 µs. The index plus its first query cost **2,605 µs** after scoring. At the observed difference of about 2.97 µs per subsequent query, it takes roughly 880 queries for that index to repay its cost relative to direct plane cutoffs. Narrow weights produced 61 groups, and direct and indexed cutoffs were much closer at 3.25 and 3.13 µs. These mask timings exclude ordered-list construction.
