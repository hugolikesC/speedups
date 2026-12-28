# Updating a display from changed cells

A display has a fixed ordered set of rows. Each row is a pure computation
over a shared table. After every replacement the consumer wants all rows,
including unchanged ones. The benchmark processes replacements in order
without looking ahead.

## Contract

A job is `(kind, initial_cells, rows, edits)`. Indices are zero-based
nonnegative integers. Each edit is `(index, replacement)`. Inputs are
immutable and every cell access uses the supplied table. The result is
`(frames, final_cells)`. Frames include the initial tuple and one complete
tuple per edit, even if the value was already present.

* **Parcel** rows give a starting leg and departure time. Each cell gives
  the next leg, earliest opening and duration. Wait for opening when
  necessary and return the final arrival time. Routes must terminate at
  -1, including after rerouting.
* **Caption** rows give a width limit and word indices. Positive word
  widths come from the cells. Greedily pack words with one space between
  neighbors. Return the starting indices of lines after the first and the
  final line width. An oversized word occupies its own line.
* **Booking** rows give a half-open slot range, group size and positive
  duration. Return the earliest start with sufficient capacity in every
  required slot or `None`.

`cases(seed)` supplies 96 rows and 80 edits per application. The fourth
job changes one brand word used by two thirds of the captions. The same
caption evaluator handles both jobs.

## Methods

`direct` redraws the display on a changed value. `strong` validates each
row against the changed index, using precomputed word sets, booking ranges
or the actual set of legs from the latest route traversal. It recomputes
only matching rows.

`optimized` reverses the lookup. A table read sets the row's bit in that
cell's integer mask. On a change, take and clear that cell's mask and
reevaluate the marked rows. Their reads register the next dependencies.
No unmarked row could first change its execution path, because every
value read along its previous path is still equal. Marks on other cells
may have become unnecessary after a branch change. Such marks cost extra
work but cannot hide a needed update. Only the mask of the edited cell
needs clearing.

If more than half the rows are marked, discard tracking and draw directly
for as long as that same cell changes. The first different effective edit
rebuilds the index from current values. This policy can lose on dispersed
high-impact edits and on a sequence that repeatedly forces rebuilding.
All methods reuse the last frame for same-value writes. They retain no
cache between jobs.

## Costs

For N cells and R rows, all methods copy N cells and evaluate R initial
rows. Forward validation tests R memberships per effective edit. Reverse
tracking allocates N mask slots and records every actual read, including
duplicates. For masks occupying up to B integer digits, each mask update,
population count or bit extraction costs O(B) in the worst case. Sparse
dispatch to K rows costs O((1 + K) B) plus evaluation and registration.
A new frame copies R answer references. An untouched frame adds only one
reference to the output. Rebuilding repeats initialization. The index
uses O(N B) space in addition to working answers and output.

This trade favors many independent rows with sparse effects. Small
displays, expensive masks, wide sharing or static relationships with
a ready-made inverse index can favor simpler alternatives.

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10+. The check
imports the benchmark by path and compares every output with a separate
reference, including reroutes, bypass recovery and small exhaustive
booking cases. It reports row evaluations and cell reads without timing.

```python
from trial import direct, strong, optimized

job = ("booking", (2, 2, 0, 4), ((0, 3, 2, 2), (1, 4, 3, 1)),
       ((0, 0), (2, 3)))
expected = (((0, 3), (None, 3), (1, 2)), (0, 2, 3, 4))
assert direct(job) == strong(job) == optimized(job) == expected
```
