# Auditing ordered ranges across edits and cache turnover

A packing carousel advances a signed number of bins or returns to its home
bin, then delivers a quantity. A query previews consecutive instructions.
A repeat runs one instruction at its original position. The ordinary stream
extends previews, revises the instruction at the next boundary, rehearses
single steps and clears the evaluator between groups.

The primary answer includes the final bin and every receipt in order. Each
receipt gives the instruction position, destination bin and quantity.
Concatenating receipts is associative and order matters. For very large
repetitions a separate report asks for just the first and last receipts and
total units, with an empty report represented by None. Its oracle computes
both destinations from the visit number and the total by multiplication.

The reference model applies edits in order to a plain list and computes
receipts from cumulative travel. Both evaluators receive immutable opaque
items and contributions that reject comparison, hashing and truth tests.
The audit checks both against the model immediately, then checks every
saved answer again after the streams finish. It verifies exact types and
requires the mutators to return None.

## Adversarial cases

* Warm a full tree, then use 16 other starting states on a strict subrange.
  An edit must still invalidate ancestors after the original state leaves
  a descendant's cache.
* Combine different endpoints across a shared cut. Move a homing instruction
  from immediately before the cut to immediately after it. Right-hand entry
  states first converge and then diverge.
* Cross the range and repetition cache capacities, change the same position
  twice, and revisit old requests. Exercise clipped final blocks, prepending
  in a one-state scan, sparse rows, empty input and counts up to 2^63 − 1.

## Replay and scope

After inspecting both modules, run
`python3 -B audit.py /path/to/interval.py /path/to/candidate.py`.
An incorrect reply raises an error with the stream, step, engine and command.
The eight streams issue 363 queries, 226 repeats, 58 replacements and nine
clears per evaluator. The run checked 1,178 retained replies across both.

No mismatch appeared in these streams. They do not cover every transition
function or callback failure. A remaining cost risk is conservative eviction.
Edits at positions 0 and 78 bracket an unchanged range from 8 through 58.
Filtering by the bounding span discards that cached reply even though neither
edit touches it. Cache hit rates are outside the scope of the audit.
