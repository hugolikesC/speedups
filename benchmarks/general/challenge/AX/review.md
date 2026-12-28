# Evaluating selected paths in a parent forest

The method transfers to scene graphs, revision histories and single-prerequisite
schedules when each state is a pure function of its parent and change. Repeated
ancestors are the opportunity. Counting distinct requested IDs alone can miss it.

The competitor marks each needed ancestor once, sorts the marked IDs and
evaluates them in a flat loop for the chosen operation. A parent has a smaller
ID, so every input is ready before its child. Gathering by the original request
tuple preserves duplicates and order. If early requests cover much of the
prefix, a density heuristic can switch to a full sweep. It checks a second
sample at the other end before extrapolating from a small prefix.

**The strongest failure case is full coverage.** Independent chains can have
few requested endpoints yet require every node. A plain topological sweep then
performs all necessary changes without path discovery. On the two independent-line
inputs every one of the 1,179 and 962 nodes was required. The first three
families had much smaller requested closures, so both selective methods could
avoid the same changes. Sorting adds up to O(A log A) work for A marked IDs,
and both methods reserve slots through the highest requested ID.

The competitor can also overestimate coverage. With deep requests at both ends
and shallow ones in the middle, its sweep evaluates 1,024 nodes for a closure
of 160. The choice changes work only. All ordered values and exact types
matched the direct replay. No elapsed-time conclusions follow from these counts.

Run `python3 -B check.py PATH_TO_TRIAL_PY` from this directory to reproduce
the comparisons and the misleading-sample cases.
