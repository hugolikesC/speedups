# Reusing the two sides of an interval independently

A report might compare many start dates with the same end date, then use
the same starts with a new end. Caching only complete answers can miss every
query. This evaluator shares partial results even when no complete interval
recurs. It needs the ordered split law for a pure scanner and an associative
join with identity. Items and contributions remain opaque.

## One-state ranges

For a long partial query find the highest differing bit of the block numbers
containing its first and last items. Clearing the lower bits of the last
block gives a cut strictly inside the interval. The left and right answers
are disjoint. Each can be reused independently given the same endpoint and
cut. Join left before right. With both halves cached a new pairing costs
one join and no scan.

On fresh input the first such query uses two scans. Each side remembers
its last computed span. If the endpoint moves outward by at most a block,
prepend or append just the newly exposed items. Moving inward generally
needs another method because joins need not be invertible.

Accumulate lengths of uncached long partial queries between edits. Once
the total reaches five quarters of their enclosing span, allow a lazy
disjoint sparse table. Each cut grows a list of cumulative folds on each
side, outward one full block at a time. Use the desired list entry and scan
at most one fractional block per side. Aligned leaves are shared across
cuts. On fresh input the working block size is half the supplied width,
rounded down with a minimum of one, when starting this partial index.

With B blocks, each block participates at most once per binary level.
Thus all aligned folds together cost O(B log(B+1)) entries and joins per
unchanged input, with at most B leaf scans. These bounds exclude the
initial scans, extensions and fractional edges. Endpoint lookup keeps
the latest cut per position and resets above max(512, 4B) entries.
Short queries below two working blocks use direct scans on a cache miss.

## Edits, state and repetition

The first edit batch copies the input to mutable storage. Apply replacements
in order and skip identical references. Changes discard the cut tables and
exact answers. An aligned binary tree retains unaffected subtrees, dropping
paths from changed blocks or clearing the tree when at least half the blocks
change. An edited stream can use this tree before admitting new cut tables.
Whole ranges can reuse the root, including a clipped final leaf.

For multiple incoming states use the tree in left-to-right order, passing
each result state into the following piece. The tree holds at most O(BS)
pairs for S states. Repetition keeps a separate column of powers per
visited position and incoming state. Each doubling consults the state
reached halfway and keeps the same absolute offset. A cold count c needs
at most S one-step scans and O(S log(c+1)) work for positive c, assuming
constant-size summaries and constant-cost callbacks. Changed positions
lose their columns. The power cache resets after a call when creations
exceed max(16384, 63S). Range and repetition answers each have 256 exact
cache slots. Clearing retains only the current inputs and configuration.

Run `python3 -B check.py path/to/interval.py` with a trusted reference file.
The checks include mixed edits, noncommuting contributions, absolute offsets,
empty and huge requests, independent instances and retained answers.

## Work counts and risks

On 8,192 integers at supplied width 64, the checker counts positions
passed to the scanner, scan calls and joins in that order. Both paths
start fresh on each row and check the complete sums.

| Requests | Reference | Candidate |
| --- | ---: | ---: |
| 256 pairings of 16 starts and 16 ends | 26688 / 600 / 2217 | 8980 / 125 / 378 |
| 256 expansions by one at each end | 25664 / 582 / 1845 | 5110 / 512 / 766 |
| 256 contractions by one at each end | 26368 / 583 / 1698 | 18304 / 658 / 910 |
| 16 disjoint intervals | 8192 / 72 / 64 | 8192 / 32 / 16 |
| Stop after two nearly full intervals | 16374 / 129 / 127 | 16374 / 258 / 256 |

The last case pays to fill both lists and stops immediately. Contraction
can increase scan calls even when fewer items are scanned. Counts omit
dictionary operations, allocation and disposal. A single edit may release
the entire sparse table. Large summaries, frequent writes or cheap native
scans can outweigh the work avoided. The implementation assumes trusted
valid inputs and does not implement validation or cache diagnostics.
