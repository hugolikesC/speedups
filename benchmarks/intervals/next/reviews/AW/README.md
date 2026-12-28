# Auditing ordered folds and repeated machine steps

A packing line changes the balance of a staging buffer. Each slot selects
a new machine phase and a signed change based on its incoming phase.
Every seventh position, starting at zero, also dispatches two units.
Repeating a slot keeps its original position. The answer includes the
final phase, step count, net change, sum of running balances and the
lowest and highest balances relative to a zero start.

Order matters. A left segment ending at balance x adds x to every
running balance of the right segment. Reversing two segments can therefore
change the sum even if the net change stays the same. Both input slots
and contributions reject comparison, truth tests and hashing.

## Independent reference

The reference stores individual balances and phases for a range.
Each fixed command in this application reaches a cycle after at most
three steps, with a period dividing six. For a long repeat the reference
checks the phase after three and nine steps. If a six-step group changes
balance by d, the running balances of group j equal those of the first
group plus j times d, numbering from zero. An arithmetic progression
gives their sum. The first and last complete groups suffice for extrema
alongside the startup steps and final partial group.

The ordinary trace uses shifting inspection windows and corrections.
The adversarial traces test a startup path joining a previously discovered
cycle away from its origin, counts just before and after that origin,
and a replacement at a position with cached repetitions. Another trace
changes one position, expands to a block and returns to a familiar edit
position after changing an exterior slot. Clipped blocks, duplicate
writes, empty requests and cache clearing are included.

## Replay and scope

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with inspected modules on Python 3.10 or later. The audit checks 595
operations per engine, including 290 queries, 248 repeats, 53 edit
batches and 4 clears. All 538 replies per engine are checked again
after replay. A mismatch raises an exception with the trace and step.

These finite traces found no discrepancy. They do not cover every state
graph or callback. Frequent changes at a repeated position can discard
all of its learned transitions, and a sequence that never reaches a
cycle within a request may still require one step per visit.
