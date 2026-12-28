# Eliminate candidate positions with shifted bit masks

Each job asks several questions about the same immutable byte data.
`direct`, `strong` and `optimized` take one job and return an ordered tuple
of integer answers. All positions are zero-based.

| Job payload | Interpretation and answer | Strong control |
|---|---|---|
| `("log", text, patterns)` | First start of each byte pattern. A question mark matches any one byte. Return −1 if absent. | Index occurrences and anchor each search at its rarest fixed byte. |
| `("catalog", columns, queries)` | Each query contains (field, minimum) pairs. Return the first row meeting every inclusive minimum, or −1. | Check the highest minimum first, then verify the remaining requirements in descending order. |
| `("floor", rows, shapes)` | Count translations of each fixed footprint that fit entirely on free cells. No rotation. | Pack free cells per row and intersect horizontally shifted rows for each vertical start. |

Collections are tuples. Catalog columns are nonempty in number, equal-length
byte strings in priority order. Ratings and thresholds are bytes interpreted
as integers from 0 to 255. Floor rows form a nonempty rectangular grid of
`.` (free) and `#` (blocked) bytes. A footprint is a nonempty tuple of
integer (x, y) offsets with minimum x and minimum y both zero. The two
minima can occur on different cells.

## Common algorithm

Build one integer per distinct predicate on demand. A byte translation
produces binary digits. Reversal makes bit i correspond to source position
i. For a requirement at offset d, shifting its integer right by d places
the outcome for position i+d at candidate start i. Intersect with the
remaining starts. A cleared bit proves that the candidate cannot win.
Stop when the intersection is empty. The least set bit gives the first
survivor, or a population count gives the total.

For a log, restrict starts by pattern length and omit wildcard tests.
Literal queries use `bytes.find`. Catalog offsets are zero. For a floor
of width w, append w blocked sentinels to every row. The x=0 footprint
cell excludes starts in the padding, and a horizontal overflow lands on
a sentinel. Reject footprints wider than the floor first. Right shifts
read zero beyond the bottom.

In either first-match application a hit at positions 0 through 7 triggers
a direct check of the next query's first eight starts. An early success
proves the first answer without building more masks. A miss on a longer
input falls back to the full mask search. Alternating easy and difficult
queries can waste eight candidate checks per switch.

For example, `("log", b"acbaxb", (b"a?b", b"?xb", b"z"))` gives
`(0, 3, -1)`. For `a?b`, starts 0 and 3 pass both fixed tests. Selecting
the lowest surviving bit preserves priority.

## Cost and replay

For source length n, building one mask takes O(n + 256) work and O(n)
temporary bytes. The job retains O(n) bits plus a dictionary entry per
distinct tested predicate. Each shift, intersection or final reduction
uses up to O(ceil(n / word size)) integer digits. Padding doubles the floor
length. Input traversal, predicate discovery, mask construction and result
materialization occur inside each call. There is no index between calls.

The four cases cover masked digit searches, selective product searches,
footprints and a second catalog with broad, rarely repeated thresholds.
In the last case a direct scan often finds a winner in the first few rows.
The prefix check avoids repeated construction but still pays for initial
mask discovery and dispatch. Short jobs and high predicate
diversity can favor simpler scans. This technique combines bitmap indexes
and bit-parallel pattern matching.

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The check compares seeds 1 and 2 and exercises additional tiny logs,
thresholds, oversized shapes, boundary conditions and saved answers.
