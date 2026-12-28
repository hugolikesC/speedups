# Ordering render jobs for shots and shared backgrounds

Before dispatch, a studio compares revisions of its render queue. Every
shot needs a completed background plate. Several shots can share a plate,
so one revised shot deadline can move a whole background job earlier.

## Input and result

Each frame is a complete tuple of byte documents. The viewer reads
production directives like these amid other export text.

```text
RENDER B001 frames=5 slots=2 spf=8;
RENDER S001 frames=9 slots=4 spf=6 plate=B001 due=120;
RENDER S002 frames=6 slots=2 spf=4 plate=B001 due=110;
```

IDs are a B or S and three digits. Each ID occurs once per frame. The
job set and links stay fixed throughout a session. Every plate has at
least one dependent shot. Document order and grouping may change.
Frame count, parallel slots and seconds per frame are positive integers
of up to four, two and three digits respectively. Only shots have a
plate ID and a nonnegative review deadline of up to six digits, in
seconds from the start of the planned session.

The estimate divides the frames into parallel waves, rounding up.
Duration is twelve seconds of setup plus the number of waves times
seconds per frame. A shot's latest start is its deadline minus its
duration. A plate must finish by the earliest of its dependent shots'
start deadlines. The example gives shot starts of 90 and 86 seconds.
The plate takes 36 seconds and must start by second 50.

Each reply lists every job as `(latest_start, byte_id, duration)` in
ascending latest-start order, breaking ties by byte ID. A negative value
means the job would have to start before the planned session.
The queue is a dispatch priority list.
It assumes the assigned slots are available and leaves contention
between simultaneous jobs to the scheduler.

## Search and graph updates

The direct implementation scans each export with a bytes regular
expression, estimates job durations and keeps the earliest constraint
per plate. The integrated implementation sends the same documents to
`engine.search`. A word boundary prevents a label such as `PRERENDER`
from scheduling production work. Repeated exports can reuse their
captured fields.

The first set of captures supplies the inputs and links for
`engine.graph()`. Later captures replace only changed numeric fields,
together in one update. The graph connects wave counts to durations,
shot starts and shared plate deadlines. Adding a frame can leave the
wave count unchanged. Moving a nonbinding deadline may leave the plate
deadline unchanged. Identical complete graph outputs reuse the previous
immutable queue.

Each synthetic session has 24 frames, eight sequence exports per frame
and six shots per plate. Local reviews edit one job at a time. Turnover
reviews compare new quality settings and slot assignments throughout
the production. Graph construction, capturing records, detecting edits
and sorting can outweigh reuse, especially when most jobs change.
Changing the job set or plate links would require rebuilding the graph.
