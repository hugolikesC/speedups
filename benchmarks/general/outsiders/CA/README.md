# Packing-line reports from cumulative meters

This application uses the track operation of target CA. The two coordinates
are running totals of packed and diverted cartons. Each interval starts at
one reading and ends at the next. For example, readings (500, 12) and
(518, 14) give (18, 2). A request for the half-open range from a to b
returns each interval's pair of counts in order, using readings a through
b inclusive. Repeated requests produce repeated views.

## Workloads

Both jobs use one two-week snapshot, sampled every 15 minutes. The line
changes its nominal throughput each eight-hour shift. Volume fluctuates
around that rate and up to eight cartons per running interval are diverted.
Each interval has a one-in-forty chance of being idle. The first running
interval after downtime has half the usual throughput, rounded down.
Counters do not reset during this snapshot.

* Ordinary reports cover the trailing eight hours every two hours. Their
  windows advance across the full history in chronological order.
* The adverse job reviews stoppages. The first idle interval of each stop
  ends one panel and begins the next. Each panel includes three adjacent
  intervals on its side where available. Two short views can therefore
  overlap even though little work is shared.

These requests come from a reporting schedule and events in the readings.
The original motion clips use crops around a few focal points or shuffled
disjoint ranges. Here the reports move steadily forward and the exception
panels are sparse with local overlap.

## Specialist

The whole request batch is available. The specialist sums the requested
lengths and finds the smallest enclosing span of the nonempty views in
one pass. If the span is shorter than the sum, it differences the span
once and slices it for each request. Otherwise it differences the readings
for each view directly. Both paths preserve order. The method also works
on signed, decreasing coordinates and arbitrary valid track ranges.

For q requests, r requested intervals counting repetitions and an enclosing
span of length h, the selector performs O(q) planning and differences
min(r, h) intervals. Materializing the answers can copy O(r) entries.
The dense path uses O(h) scratch space. The direct path takes a temporary
slice of each view's readings. Several separated clusters may repeat work
within clusters or cause unnecessary processing between them. The rule
does not price allocation or copying.

Run `python3 -B check.py PATH_TO_TRIAL_PY` on CPython 3.10 or later.
