# Fixed groups versus adaptive shared checks

The competitor partitions phrase searches and itineraries by their first
requirement. One failure skips the entire group. On success it tests each
distinct remaining condition in that group once and clears the positions
that require a failed condition. Groups own disjoint output positions, so
their survivors combine by OR. Empty rules start matched. Inventory takes
a different path because its comparisons are cheap. One flat loop unions
the masks of failed requirements without checking survivor counts or
reordering tests. This also works when nearly all inventory is available.

This transfers to pure conjunctions whose authors put a selective routing
condition first. The main risk is repeated work across groups. With 32
passing leads and the same 16 trailing conditions, the grouped plan makes
544 tests per report versus 48 for a global plan. It also stores 512
separate trailing masks. A global plan can pay less when many groups survive.

Across seeds 1 and 2 the grouped plan requires 1,935 phrase tests for 120
reports and 2,346 window tests for 96 calendars. The set-based control
requires 3,240 and 4,848 respectively. The inventory loop and that control
both require 5,376 comparisons per 96 snapshots in each inventory family.
These structural counts exclude setup, mask operations and output. They
compare with the set control only. The adaptive evaluator can skip additional
tests, and the counts do not establish a speed ranking.

Run `python3 -B check.py /path/to/trial.py` with the reviewed module.
