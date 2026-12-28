# Reusing prefix results after edits

Each job is `(operation, items, events)`. Items have fixed positions.
An integer event k asks for the complete state after the first k items
in their current order, including k = 0. A pair `(index, replacement)`
changes one item at a zero-based index. Each method returns a tuple of all
read results in order. No future events are inspected.

| Operation | Item and transition | State returned |
| --- | --- | --- |
| press | A job has a release time and durations for printing and binding. Each stage serves jobs in order, starting as soon as both the job and machine are ready. | Completion times at both stages, initially (0, 0) |
| wrap | A word occupies 1 to 40 columns. Insert one space between words on a line, wrapping at 40 columns. Width 0 forces a new line. | Zero-based line and occupied columns, initially (0, 0) |
| blend | An RGBA brush dab has four 8-bit channels. For each color channel use `(old*(255-a) + incoming*a + 127)//255`. | RGB pixel, initially white |

For example, `("wrap", (20, 19, 2), (2, 3, (1, 20), 2, 3))` returns
`((0, 40), (1, 2), (1, 20), (1, 23))`. The two earlier replies survive
the edit that pushes the second word onto a new line.

## Three online implementations

* `direct` folds each requested prefix from scratch with `reduce`.
* `strong` retains every computed prefix state up to the earliest changed
  item. A longer read fills only the missing suffix with `accumulate`.
* `optimized` keeps the old suffix too. A bit marks each edited transition
  in the computed region. Start at the first mark required by the read.
  Replay until the new state equals the old one, then jump to the next
  independent mark. If a read stops mid-repair, mark the next transition.
  After 12 consecutive differences with more work requested, discard
  the remaining suffix and use the same bulk extension as `strong`.

An unmarked transition still maps its stored predecessor to its stored
successor. Processing marks left to right makes the predecessor exact.
An equal successor therefore reconnects to the old computation up to the
next mark. This relies on deterministic steps, immutable state and equality
that preserves every future observation. No callback side effects are allowed.

Each call copies N items and materializes R replies. Cached methods initialize
N+1 state slots. Bulk extensions also pay for a slice and temporary results.
Direct evaluates the sum of requested lengths in transitions. Each replayed
or extended transition lies in the suffix the strong control needs to fill,
and is visited at most once per read. Repair adds state comparisons and
mask operations per edit or run. Python mask costs grow with the number of
integer digits. Storage is O(N + R) for these bounded states.

Idle gaps, line breaks and integer rounding can restore a previous state.
A changed line count can persist. In the fourth job, short release gaps and
early changes keep the print shop busy. Completion times can differ through
the entire suffix, leaving repair overhead with no transition savings.

## Checks

Run `python3 -B check.py` in this directory with Python 3.10 or later.
It verifies complete replies against independent formulas, exhaustive short
queues, partial reads, late edits and longer mixed streams. Each row reports
seed, case, reply count and transition calls for direct, strong and optimized.
The counters are outside the benchmark functions.
