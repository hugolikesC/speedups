# Utilization at simultaneous handoffs

The public index agreed with the independent reference on all checked
windows and instants. The clearest optimization opportunity was a schedule
with many simultaneous arrivals and departures. Occupancy can remain
constant across thousands of handoffs even as the number of distinct
bookings changes at every one.

## Reproduce the audit

From the directory containing `audit.py`, set `ROOT` to the repository
root containing `speedups/intervals.py` and `SLOT` to the compute wrapper.
Run this command with assertions enabled.

```sh
"$SLOT" python3 -B audit.py "$ROOT"
```

The script loads only the interval module from that root. It compares
the public index and a separate prototype with a reference that clips
each booking, merges overlapping spans for covered time and uses a heap
of end times for peak occupancy. Ends at a start time expire before that
start enters the heap. Instant counts come from direct membership tests.
The prototype uses the public module's peak helper. The reference does
not use any index internals.

The tests enumerate 1,001 multisets of up to four nonempty bookings
over five unevenly spaced coordinates. Ten empty bookings are added to
each multiset. This gives 55,055 windows and 10,010 instants before
the additional cases. They include exactly tied starts and stops,
repeated intervals, gaps, integer-index objects, one-pass input,
retained results, reversed bounds, invalid types and empty input.
Further checks translate and scale times by large integers, triple
every booking and reverse the input. Tripling multiplies overlaps,
total and peak by three while preserving covered time. Scaling time
multiplies the two durations.

## Why simple cancellation fails

Take two copies of each of `[0, 5)` and `[5, 9)`, one `[1, 8)` and
an empty `[5, 5)`. Depth is three immediately before and after 5.
The window `[4, 6)` returns `Utilization(5, 6, 2, 3)`. Deleting the
turnover information at 5 would lose two overlaps. The window
`[5, 6)` returns `Utilization(3, 3, 1, 3)`. The two new bookings are
already present at its left edge. The empty window at 5 returns four
zeros.

For a nonempty integer window `[a, b)`, let A(t) count starts through
t after excluding empty bookings. The overlap count is exactly

```text
active(a) + A(b - 1) - A(a)
```

Every intersecting booking either contains a or starts strictly between
a and b. These groups are disjoint and every repeated copy contributes.

## Prototype

Retain depth, integrated depth, covered time and the peak table only
at endpoints where depth changes. At each such endpoint also save
cumulative arrivals. Inside a constant-depth segment, preserve the
remaining starts separately. If their timestamps form an arithmetic
progression and the arrival multiplicity is constant, store the first
timestamp, spacing, multiplicity and count. Before the first handoff
the increment is zero. Thereafter one integer division gives the number
of elapsed handoffs, capped at the stored count. This cap matters if
the final stretch is longer than the regular spacing.

Any disagreement in spacing or multiplicity keeps the exact interior
timestamps and cumulative counts for binary search. The tests include
a late change to each property in isolation. The other three answers
depend only on depth, so combining adjacent equal depths preserves
both integrals and every range maximum. Two bounds checks and the
empty-window guard precede the counting formula.

## Work counts and limits

Each entry shows public index / prototype. Peak cells count entries
across all levels of the peak helper. Products count nonzero segment
lengths multiplied by their active depth during construction.

| Schedule | Nonempty bookings | Depth entries | Products | Peak cells |
|---|---:|---:|---:|---:|
| Regular handoffs | 3,074 | 1,025 / 2 | 1,024 / 1 | 141 / 1 |
| Changing tiers | 1,284 | 517 / 130 | 516 / 129 | 59 / 11 |
| Nested bookings | 156 | 260 / 260 | 259 / 259 | 25 / 25 |

The regular case has two continuous bookings and three copies of each
of 1,024 consecutive 11-unit bookings. It also has 64 empty bookings.
For 128 windows of length 257 slots, half starting exactly on a handoff,
replaying the public index's two binary searches counted 2,516 sequence
reads. The prototype uses one constant-depth segment with 256 integer
spacing divisions across those windows, no binary searches and no
range maximum calls. Another 128 empty windows bypass both search paths.

This can reduce query work from logarithmic to constant in the number
of endpoints for a single regular segment under fixed-cost integer
arithmetic. Both implementations still ingest every booking and sort
the distinct nonempty endpoints. The prototype also verifies the
progression, temporarily buffers interior events and retains extra
metadata. On the nested input no endpoint disappears. Irregular
handoffs can require extra binary searches, and wide integers can
make division costly. These counts establish no elapsed-time gain.
A production version could keep the current layout when few endpoints
have zero net change and reserve the extra bookkeeping for schedules
with long, repeated handoffs.
