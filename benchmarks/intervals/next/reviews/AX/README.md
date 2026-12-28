# Interval audit with label stock accounting

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with Python 3.10 or later after inspecting both modules. The two arguments
are trusted Python files. A failed check exits with a nonzero status.

Each row loads blank labels and prints a batch. Every completed group of
P printed labels consumes a separator. The incoming state counts labels
since the last separator. A summary reports the number of visits, final
stock change, sum of balances after each visit, and both extreme balances
with their first absolute row positions. Negative balances represent
shortfalls. Order matters because a preceding stock change shifts every
later balance. Items and summaries reject comparison, hashing and truth
tests.

The independent oracle derives each balance from cumulative loads, total
printing and the initial phase. For large repetitions, P visits return to
the incoming phase. Successive groups of P shift all balances by the same
amount. The oracle sums that arithmetic progression and checks extrema in
the first group, last group and remaining visits. Repetitions keep their
original row position.

The ordinary stream edits a print schedule while querying overlapping
ranges. Adversarial streams change both sides of a cached split, reuse
the same endpoint under different phases, and edit a one-row final block.
They include repeated replacements at one position, dense rewrites and
repetition counts up to 2^63 − 1. A further stream varies 13 phases at a
common split to stress cache turnover.

Each engine matched the oracle on 373 queries, 201 repetitions, 31 edit
batches and 7 clears. All 1,148 saved query and repetition replies across
the two engines were checked again after engine disposal.

These checks cover valid inputs and periodic phase transitions. They do
not exhaust arbitrary transition graphs or establish a performance result.
Alternating edits on opposite sides of a frequently used split can discard
both sets of summaries before the next useful lookup.
