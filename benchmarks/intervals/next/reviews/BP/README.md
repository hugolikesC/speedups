# Auditing interval reuse after scattered revisions

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` after
reviewing both source files. The audit loads those two modules, gives each
the same operations and compares both to a separate calculation. A mismatch
raises an exception and exits unsuccessfully.

## Motion model

A carriage reads indexed commands. Each step moves by its target minus
the command's absolute slot, plus a correction for the current phase.
The command then advances the phase by a signed number of positions on
a circular dial. Every interval starts at zero displacement. A repeat
uses the same absolute slot on each visit.

The answer contains the exit phase, step count, net travel, lowest and
highest displacement, and sum of displacements after each step. Joining
two paths shifts every position in the second by the first path's net
travel, making order observable. Items and contributions are immutable
and unhashable. Comparison, indexing, iteration and truth tests on their
wrappers raise errors.

The interval oracle reconstructs all phases and positions with prefix
sums. The repeat oracle uses the fact that a fixed phase advance returns
to the same phase after one dial length. Complete laps translate the path
by an arithmetic progression. The first and last complete laps and the
remaining partial lap give both extrema, even for a negative drift.
This checks counts through 2^63 minus one without expanding the run.

## Coverage

Two ordinary schedules mix random ranges, repeated positions, revisions
and clears with one and seven phases. The adverse schedule revises the
same adjacent and scattered positions until the evaluator can reuse the
gaps. It changes the phase entering those gaps, edits several gaps across
two batches, then returns to earlier phases. Retiring only the entry for
the current phase would leave stale answers. Other probes exercise the
exclusive right endpoint, duplicate writes, clipped blocks, cache eviction
and clearing with pending edits.

Each implementation passed 313 queries, 203 repeats, 56 replacements
and 6 clears. All 1,032 replies across both implementations were checked
again after releasing the evaluators. These finite cases cover additive
phase changes. They do not establish correctness for all transition
systems. A gap with more than four recurring input states can repeatedly
lose its saved entries even when its contents never change.
