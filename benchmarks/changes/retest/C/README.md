# Configuration edits and build readiness

`cases(seed)` yields two synthetic streams in a fixed order. Each tuple
contains a name, an evaluator, an initial dictionary and a list of
`(delta, requests)` frames. Apply every edit before answering a frame.
A value of `None` deletes the key. Generation uses one local
`random.Random(seed)`. All names, settings and schedules are invented.

## c-retention

An editor shows 40 backup feeds. Each active feed uses a local JSON
retention policy when present and otherwise inherits a named preset.
Its signed headroom in MiB equals the tier's per-feed limit minus the
daily volume times the retention days times the copy count. A negative
integer signals a shortfall. Paused feeds return `None`. Incomplete or
invalid settings produce text diagnostics.

Five editing sessions include a partial document, changes to a preset
while a local override is active, removal of that override, and a pause
and restart. The same feed can appear in both the dashboard and the
detail pane. Limit edits can arrive with no requests. This model assumes
constant daily volume and full copies, without compression.

## c-build-gates

A simulated build runs 192 jobs across eight stages and three runner
pools. Each tick publishes finished artifacts and available slots. The
queue asks whether each waiting job has a free slot in its pool and all
of its immediate prerequisites have finished. The Boolean query stops
on a full pool or the first missing artifact. Its reads can change even
while the answer stays false.

All candidates see the same pre-dispatch slot counts. Multiple jobs can
therefore be ready for one slot. After the queries, each pool takes the
first eligible jobs in queue order up to capacity. Jobs run for one to
five ticks and always succeed. The last frames can have an empty queue
while running jobs finish. Timing excludes the schedule generator.

## Reproduce

Run `python3 -B check.py 41 19` here using CPython 3.10 or newer. The
checker parses the generated policy subset independently, reconstructs
dispatch using sets of prerequisites, and verifies exact output types,
input shapes, read-set changes and deterministic generation. It reports
the median of seven full direct replays, including state updates and
output lists. At seed 41 on CPython 3.15.3 the 46 editor frames took
about 2.0 ms and the 115 queue frames took about 3.1 ms. Host load and
the generated schedule affect these times.
