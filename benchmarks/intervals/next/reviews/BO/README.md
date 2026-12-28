# Checking ordered interval summaries with a drawing preview

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
Python 3.10 or later. The audit compares both evaluators with a geometric
oracle. Any mismatch raises an exception with the scenario and operation.

A drawing consists of moves on a triangular grid. Each move advances the
pen and then turns it by a number of sixths of a revolution. A preview
reports the final heading, move count, displacement and the bounds of all
stroke endpoints along both grid axes. Each extreme includes the absolute
source position of the first stroke to attain it. Empty previews return
the supplied identity. The input and contribution wrappers reject hashing,
comparison, truth tests and ordinary mutation.

Joining previews translates the right bounds by the left displacement and
retains the earlier witness on ties. The oracle walks the pen directly and
selects extrema from the visited points. For repeated moves it keeps the
same source position throughout. A nonzero turn in six-heading mode returns
to the starting position and heading after six steps, so one orbit and the
remainder suffice. Straight repetitions need only their first and last
endpoints. This covers counts through 2⁶³ − 1 without expanding the path.

The ordinary preview changes headings, edits strokes and revisits ranges.
The adversarial trace fixes the heading and uses 47 moves in blocks of four.
It exercises more than 512 distinct long ranges, then edits the clipped
last block twice before moving elsewhere. Several pending batches touch
five of twelve blocks, then six, with partial reads before the full reads.
These cases challenge stale boundary fragments, reuse of an old exterior
after the edited block changes, and loss of pending repairs.

| Trace | Queries | Repetitions | Replacements | Clears |
|---|---:|---:|---:|---:|
| Drawing preview | 50 | 52 | 7 | 1 |
| Boundary changes | 707 | 8 | 19 | 1 |
| Empty drawing | 1 | 0 | 1 | 1 |

Both evaluators matched the oracle on these 848 calls apiece. All 1,636
saved query and repetition replies also matched after releasing the engines.
The audit covers one and six states. It does not exhaust possible callback
laws or force the large repetition cache to evict entries. Moving edits from
one block to another can require rebuilding a tree after the earlier exterior
summaries become unusable.
