# Summing tour bus timetable changes

Each district stores a repeating tour, then any shared approach and hotel runs. Every run is contiguous. Its last edge returns to its start or joins an earlier run.

A reverse pass within each run records the tour offset or negative distance to the hub. Each balance holds the remaining pickup adjustment in seconds or the negated adjustment from the hub. Subtract the ending balance from the starting balance and add one tour’s adjustment per wrap. A trip ending before the hub can cross only one boundary.

Sparse batches trace at most six hotel legs, three approach legs and 70 tour legs per request. These bounds keep local sums within signed 32 bits. Ordinary timetable products fit signed 64 bits. Larger rates use arbitrary precision.

Work and storage are linear in blocks plus requests. The method requires this district layout and these route length bounds.
