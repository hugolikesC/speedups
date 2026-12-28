# Interval audit with tab stops and edited glyph widths

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` after
reviewing both modules. The script loads the two supplied files and checks
both engines independently. A mismatch raises an exception.

A line editor measures a range from a starting column modulo eight.
Glyphs occupy one or two cells. Tabs advance to the next multiple of eight,
including eight cells at a stop. The answer gives the final column modulo
eight and four integer metrics. These are the glyph count, cell count,
sum of right edges relative to the starting column and sum of source
indices across occupied cells.

Joining two fragments shifts every right edge of the second fragment
by the width of the first. The join therefore depends on order. The oracle
instead walks a single absolute cursor. For repeated glyphs it sums an
arithmetic progression of edges, keeping the same source index on every
visit. This covers counts through 2^63 − 1 without expanding them.

## Traces

The ordinary trace previews overlapping windows, edits glyphs and repeats
measurements. The adverse trace switches from disjoint fragments to shared
interiors, then changes the incoming state of an unaligned interval. Its
137 glyphs span nine blocks of width 17, with just one tab in the last
block. A change near the beginning can alter how far that tab advances
even though its own block was untouched. The trace also moves between two
overlapping intervals, overwrites positions repeatedly within one batch
and revisits cached powers after edits.

| Calls per engine | Query | Repeat | Replace | Clear | Saved replies |
|---|---:|---:|---:|---:|---:|
| Ordinary | 32 | 20 | 11 | 1 | 52 |
| Adverse | 162 | 22 | 13 | 2 | 184 |

Both runs matched the independent answers and exact types. The script
rechecked each reply after dropping the engine references. Items and
summaries reject equality, hashing, truth tests and mutation.

The audit covers two deterministic histories. It does not exhaust cache
eviction, state counts or possible associative operations. Alternating
incoming states can require rebuilding summaries when a node retains
just one state, even if its contents stay fixed.
