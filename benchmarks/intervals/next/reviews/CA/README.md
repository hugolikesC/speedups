# Auditing interval caches with a carton packing log

A packing line fills cartons of 12 units. Each slot supplies a batch,
possibly enough to close several cartons. The input state is the number
of units already waiting in an open carton. The report gives the closing
count, first and last closing slots, largest gap between consecutive
closings, sum of their slot numbers and total units waiting at the ends
of the visited slots. A report with no closings has empty endpoints.

Joining reports preserves the order of the slots. The largest gap may
cross the boundary, so the join must also consider the distance from
the left report's last closing to the right report's first. A slot
with no closing may still contribute to the waiting total.

## Independent checks

The query oracle lists every closing slot and computes the report from
that list. Repetitions use a different calculation. Every visit retains
the original slot number. Division of total units by 12 gives the carton
count and final fill. After 12 identical visits the fill returns to its
starting value, so a 12-entry cycle and a tail suffice for the waiting
total even at the maximum count.

The ordinary example mixes daily corrections, forecasts, overlapping
ranges and clears. The adversarial example updates all six blocks, then
widens and moves the edited interval. It tests both ends of cached ranges,
duplicate edits, a clipped last block and repeated actions after edits.
Adding 12 units preserves the state passed to a cached suffix while
changing the report. Adding one unit also changes the entering state.

Run `python3 -B audit.py ORIGINAL_PATH CANDIDATE_PATH` with two reviewed
Python files. The audit checks both implementations against the oracle,
including exact types, empty results, mutator returns and retained answers
after engine release. Opaque items and reports reject comparison and
hashing. The script prints operation counts and exits on a mismatch.

The tested traces contain 289 operations per engine and 500 retained
replies across both engines. They do not exhaust all possible cache
histories or test the repetition cache's memory limit. Alternating input
states can force repeated scans when each side keeps only one state.
