# Choosing worker allocations for bulk imports

This application uses the `profile` operation of target J. A service
keeps an integer estimate of records imported per planning interval at
each worker count from 0 through 96. The planner can split time between
two configurations while meeting an exact average worker allocation.
It needs the configurations that support the best average throughput.

A time split gives a weighted average of both coordinates. The upper
boundary of all such mixtures is the least concave majorant of the rate
table. The report lists its vertices in increasing worker count and
omits collinear interior points. This interpretation assumes divisible
time, fixed estimates during planning and negligible switching costs.
It makes no prediction about the performance of an actual service.

For example, take the five rates `(0, 100, 180, 210, 260)`. Equal time
at two and four workers gives 220 records at an average of three workers.
The three-worker setting enters the report if its estimate rises to
221. At exactly 220 it lies on the chord and adds no vertex.

## Two revision patterns

The horizontal coordinate is a resource choice. A revision can affect
a whole range of choices, unlike an isolated correction to a survey.
`cases(seed)` creates two synthetic tables. Rates grow toward a capacity
limit, reaching half that limit at a configurable worker count, with up
to one percent variation before rounding down. Zero workers stay idle.

* In ordinary use, each of 18 reviews recalibrates two to five adjacent
  worker counts. A repeat reading within a review replaces the earlier
  reading at that setting.
* During a storage migration, capacity and saturation change in three
  stages. Each stage has five reviews sampling one configuration in each
  of six bands, followed by a refresh of all 96 busy settings. Unmeasured
  settings keep their last estimates. The resulting tables can mix
  estimates from different stages.

Both jobs return the initial report and a complete immutable report
after each batch. Only the final values of a batch are visible.

## Specialist and tradeoffs

`special(payload)` starts with a full monotone chain. On a revision it
locates the edited span in the old chain by binary search. If the span
lies inside one chord and all its points still fit below or on that
chord, the old answer stands.

Otherwise it rescans the span. If the first or last affected vertex
falls, the scan expands on that side to the next untouched vertex.
Every omitted point still lies below or on a chord between retained
input points. The repair can pop vertices from the old prefix. Once two
consecutive old suffix vertices survive, their unchanged chord leads
into the same strictly decreasing slopes, so the rest can be appended.

The method uses no future revisions. It pays for initial construction,
ordered writes, scanning, removing vertices and copying revised reports.
Widely separated edits can force a scan across almost the whole table.
A falling vertex can expose many hidden points even after a single write.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later and
the trusted target file. The independent reference follows the maximum
outgoing slope, taking the farthest endpoint on ties. Checks include
prefixes, saved replies, endpoint changes, aliases and repeated writes.
