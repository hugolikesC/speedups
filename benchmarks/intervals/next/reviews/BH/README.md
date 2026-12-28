# Audit of ordered interval and repetition summaries

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` on
trusted modules with Python 3.10 or later. Both engines receive the same
operations. Independent expected values determine the verdict. The script
raises on a wrong value, type, order, identity for an empty request or
mutator return. Inputs and contributions reject comparisons, hashing,
iteration and truth tests. Saved replies are checked again after the
engines have been dropped.

## Printer placement log

A glyph advances the current column by its width. Zero width represents
a carriage return. The oracle records every absolute source position,
incoming column, glyph width and Boolean wrap flag in order. A repeated
glyph keeps its original position.

The 67-item layout has a clipped last block. With nine possible columns,
a full query caches a parent, then eight other starting states revisit
only its left child. The ninth state can displace the child's old entries.
A sparse edit must still retire the parent. Other checks cover left and
right extensions, repeated writes to one position, empty requests, dense
edits, cache turnover and clearing while retaining the edited data.

## Rotary feed

A feed reduces a countdown by its stride until it enters a rotation of
that length. Each visit deposits a weight derived from the incoming state
and absolute source position. The summary contains length, total weight
and the sum of weight times one-based visit number. Joining two summaries
must shift the right-hand visit numbers by the length of the left.

The oracle sums occurrences of each phase as an arithmetic progression.
This checks counts through 2⁶³−1 without expanding the output. Tests on
128 and 129 states cross the direct-addressing boundary. They enter a
known cycle from a second path, stop before and after the anchor, change
the stride and revisit a position after exhausting the point directory.

## Scope

Per engine the layout uses 270 queries, 12 repeats, 12 edit batches and
three clears. The feed uses 310 repeats, two edit batches and two clears.
All 611 operations per engine agreed with their oracles. The script also
rechecked 1,184 saved replies across both engines.

These examples cover valid calls only. Different visit orders can share
the same total and first moment, so the compact feed summary cannot detect
every possible permutation. The placement log checks exact order directly.
The point directory uses insertion order, so cycling through more positions
than fit can discard a useful route before its next use. The checks do
not measure resource costs.
