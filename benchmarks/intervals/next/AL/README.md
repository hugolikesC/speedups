# Pay for interval summaries as requests accumulate

`candidate.make` accepts the interval factory arguments and returns an
independent engine. The reference class argument is unused. This version
assumes valid sequential calls, immutable inputs and pure callbacks with
the ordered split law and a two-sided identity. It omits input validation
and cache diagnostics.

## Admission and retirement

The first range miss goes directly to the scanner. A cache holds up to
256 exact replies keyed by both endpoints and incoming state. Only
stateless misses at least two supplied block widths long count toward
building an index. Their cumulative length must exceed 1.5 times the
span they cover, measured from the smallest start to the largest end.
After an edit the threshold uses the entire array length because building
a repairable tree touches the whole array. These thresholds are heuristics.

* **Static intervals.** Divide the array into blocks of half the supplied
  width, rounded down to at least one. The highest differing bit of the
  first and last whole block indices identifies a midpoint between them.
  Grow a list of suffixes to its left and prefixes to its right only as far
  as requested. Each side extends by one adjacent block per step. Joining
  the two entries covers the interior exactly, with no overlapping term.
  Scan partial edges at their original offsets. For B blocks there are at
  most B cached leaf scans and O(B log(B+1)) cumulative entries. Once both
  sides reach the endpoints the interior needs at most one join.
* **Edits.** The first change discards static summaries. Once admitted,
  a flat segment tree defers repair until an indexed request. It joins
  affected children in order and stops propagation when the same immutable
  object survives. After two repairs at the same isolated position in a
  block of at least four items, keep both flanks. Subsequent repairs there
  scan one item and cost up to two extra joins. A different edit retires
  the split. A batch is applied in order, skipping only identical objects.
  Pending changes to at least half the blocks retire the tree. Before
  admission the batch length estimates this pressure. The tree uses O(B)
  entries and repairs at most one logarithmic path per dirty block.
* **Repetitions.** Memoize one-step transitions at the original index.
  Above eight visits, trace the orbit until the request ends, a known
  route is reached or a state repeats. Choose the first repeated state as
  cycle origin. Store ordered paths to that origin, cycle prefixes and
  powers of a complete cycle. All starting states reaching that origin
  share the powers. Compose the path, whole cycles and residual prefix in
  order. A request ending before the origin walks cached steps. For S
  states and count c the cold work is O(min(S,c) + log(c+1)) with compact
  summaries. Up to 128 positions retain reached states, at most 63 powers
  per cycle and 128 exact requests per position. Editing one position
  removes its repetition data. Full memo tables clear on insertion.

Stateful range misses use direct scans. `clear()` releases all summaries
and admission history, keeping current items. Storage bounds count
entries. Large contributions can dominate both storage and join costs.

## Reproducible callback counts

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with a trusted reference.
Each entry below lists scan calls, items scanned and joins, including
initial setup. All outputs are checked in order.

| Trace | Reference | Candidate |
|---|---:|---:|
| 31 starting states on a 31-state cycle, 2⁵⁰ visits each | 31 / 31 / 1550 | 31 / 31 / 190 |
| Two long ranges plus 256 overlapping ranges | 65 / 8190 / 1599 | 129 / 8190 / 383 |
| Same first two ranges only | 65 / 8190 / 63 | 129 / 8190 / 127 |
| 32 edits at changing locations with full queries | 96 / 10176 / 249 | 96 / 10176 / 249 |
| Same edits concentrated at one location | 96 / 10176 / 249 | 98 / 8349 / 309 |

The range and edit traces use 4096 items and width 64. Short streams can
pay for summaries they never reuse. The fixed-position split saves scans
of unchanged items at the expense of joins. These counts exclude lookup,
slicing, allocation, validation and reclamation costs. They cannot establish
a runtime improvement.
