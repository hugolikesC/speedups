# Find platform clashes in a model railway timetable

A club runs trains along the same line during an exhibition. After each timetable revision, the dispatcher wants the longest double bookings on the platform board. Two trains conflict only at the same station on the same platform. Occupancy starts on arrival and ends just before departure, so another train may arrive at the departure minute. Three trains sharing a platform produce up to three pairwise clashes.

Each frame returns up to k rows of the form `(station label, platform, train A, train B, start, end)`. Start and end bound the overlap in model minutes. Longer overlaps lead. Equal lengths favor the earlier station in route order, then the smaller train IDs in lexicographic order with A less than B. Signs can be renamed without altering that order.

## Inputs

The setup gives station labels, a tuple of train runs and k. Each train visits every station once, in order. A stop holds three integers. The first gives the arrival minute from midnight at the first station and travel minutes from the previous departure elsewhere. The other two give dwell minutes and platform number. Times are nonnegative, dwell and platform are positive, and all calculated times fit signed 64-bit integers. Train and station IDs start at zero. The number of station and train-pair combinations must be at least k, with k positive.

A frame contains station replacements `(station, label)` and stop replacements `(train, station, minutes, dwell, platform)`. All edits take effect together. Both streams use 24 trains, ten stations, eight board slots and 20 frames. Local revisions switch individual platforms, adjust a dwell or replace a sign. Turnover revises the start and another stop for half the trains at once.

## From timetable to ranking

The direct implementation recalculates the visits, compares each against earlier bookings grouped by station and platform, and sorts only positive clashes.

The integrated version uses `graph()` to link each departure to the next arrival and each arrival to its departure. A dwell edit can move a whole suffix of a run. A platform edit leaves the times intact. The 240 visits feed 2,760 fixed station and train-pair slots in `rank(initial, k)`. Slot order encodes the tie rule. Even pairs on different platforms keep a slot with score zero, so a platform change can create a new winner.

A reverse index lists the slots involving each visit. Comparing graph outputs identifies changed visits. The union of their slot lists avoids sending two replacements for one pair. Only changed overlap lengths reach the ranking. The board omits zero scores and always renders winners from current times and signs, since a clash may move without changing length.

Graph compilation, the initial ranking and the reverse index all cost work up front. The pair table grows quadratically in the number of trains per station. Even one timetable edit requires reading the complete graph output here. Extensive retiming can affect most pairs, while the direct approach can skip many comparisons when trains use different platforms.
