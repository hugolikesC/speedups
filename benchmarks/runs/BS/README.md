# Tabbed lines

`cases(seed)["tabbed-lines"]` returns a transition table pair and a list of
independent text fragments. The result of `special(spec).apply((start, runs))`
is the final column modulo the tab width and the total horizontal cell
advances across all lines. The initial column phase is `start`. Each run
`(symbol, count)` repeats one event, with zero copies leaving both values
unchanged.

| Symbol | Event | Effect |
| --- | --- | --- |
| 0 | Space or ordinary one-cell glyph | Advance one cell |
| 1 | Horizontal tab | Advance to the strictly next multiple of the width |
| 2 | LF | Return to column zero at no horizontal cost |
| 3 and above | Stored row | Print its tab-separated fields, then LF |

The generator chooses a width of 4 or 8 and three to six stored rows. The
first copy continues the current line. Further copies start at column zero.
Each row is one event, regardless of its field lengths. The tables contain
all row costs indexed by starting phase. Each of 72 to 88 fragments has four
to ten groups and an optional trailing space run. A group contains up to
five literal runs followed by 384 to 960 copies of a row. Two additional
requests cover empty input and a skipped tab.

For example, take width 4 and symbol 3 with body `"  \txxxxx"`. Starting at
column 3, the first copy reaches column 13 and the second reaches column 9
from zero. Both include LF, so `(3, ((1, 0), (3, 2)))` returns `(0, 19)`.

The specialist adds a space count directly and advances the phase modulo
the width. Every other positive run resets the phase. It charges the first
copy at the incoming phase and all remaining copies at phase zero. It
retains the existing cost table, takes constant setup and auxiliary space,
and performs O(number of runs) arithmetic operations. Exact integer costs
grow in bit length with the total. The formulas assume this display model,
with fixed tab stops, single-cell glyphs and no wrapping.

Run `python3 -B check.py` from this directory. The checks compare both seeds
with step-by-step evaluation, interleave independent engines and verify
large counts using repeated squaring.
