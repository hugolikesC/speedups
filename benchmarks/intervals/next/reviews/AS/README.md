# Auditing ordered interval reuse

Run `python3 -B audit.py PATH/TO/interval.py PATH/TO/candidate.py` with
Python 3.10 or later. Review both files before running the check. It loads
each file as executable Python. Any mismatch raises an exception.

The ordinary workload previews a catalog as text on 40-column lines.
Every fifth absolute position uses an extra space between words. Edits,
overlapping proofs and repeated words must preserve the printed order.
The oracle constructs each line literally and records every word, its
absolute position, starting column and line break flag. A second pass
reuses the same interval boundary across different entering columns
and enough distinct reads to evict earlier exact replies.

The card workload puts one product on each card. With 80 items and three
per block, there are 27 blocks and a short final block. Repeated edits
let the evaluator reuse both sides of one block. Moving the next edit
across the change in heap numbering tests whether the old block is still
repaired. A batch spanning all blocks, duplicate writes and cache clears
exercise further invalidations.

The repetition test uses two paths that meet before a five-state cycle,
another entrance and a fixed point. It tests partial turns, exact turns,
changes to the repeated item and counts up to 2⁶³ − 1. The required
contribution is the length and the first and last six stamped tokens,
or all available tokens at either end of a shorter run. After four steps
every starting state is periodic with period dividing five. The oracle
uses this fact to evaluate each requested token directly.

Items and contributions are immutable, unhashable wrappers that reject
ordinary comparison and inspection. The audit compares both engines to
the oracle, checks exact types and rechecks earlier replies after each
workload releases its engines.

The run covers 477 queries, 439 repetitions, 89 replacements and seven
clears per engine. All agreed in the checked examples. These cases do
not exhaust transition graphs or test the largest cache retention limits.
A short repetition ending before the stored cycle boundary can still
require a separate join for each remaining step.
