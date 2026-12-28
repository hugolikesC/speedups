# Choosing eight custom furniture assemblies for dispatch review

A workshop compares queues of frames, doors, drawers and shelves. Each
ticket asks what would happen if that piece went next at its assigned
bench. The panel shows eight positions most at risk of missing a dispatch
cart. Tickets are independent previews. Selecting one consumes no bench
time. Identical tickets can represent different pieces and occupy separate
positions.

## Ticket and workshop state

The integer on a ticket packs four fields, starting at the low end.

| Bits | Meaning |
| --- | --- |
| 0 to 1 | Fixture in frame, door, drawer, shelf order |
| 2 to 3 | Bench A through D |
| 4 to 10 | Assembly time from 1 to 127 minutes |
| 11 and above | Cart departure minute from 0 to 1440 |

The sixteen fields give each bench's free time and mounted jig, and each
fixture's fitting duration and parts kit arrival. For example, bench A
uses `free_A` and `jig_A`. Doors use `fit_door` and `kit_door`. Jig numbers
run from 0 to 3. Times and durations are integers from 0 to 1440 minutes,
with all timestamps relative to shift opening. Each frame replaces the
listed fields before evaluating any ticket.

If the jig is already mounted, the score skips the fitting field.
Otherwise fitting starts when the bench becomes free. Kit delivery can
overlap fitting. Assembly starts at the later of bench readiness and kit
arrival. Finishing minute minus cart departure gives signed lateness.
For example, a bench free at minute 100 with eight minutes of fitting
and parts arriving at 113 can finish a twelve-minute door at 125. A cart
at 120 gives five minutes of lateness.

On-time work receives band zero. Positive lateness rounds up to ten-minute
bands capped at six. The panel sorts by decreasing band, then by increasing
zero-based position. A later piece within the same band cannot displace an
earlier one even if its raw lateness is greater.

## Changing queues

The ordinary session alternates among two delivery lists, a shared loading
window and a view of the whole floor. Each view interleaves pieces from
different lots. Matched pieces often have identical tickets. The planner
revisits queues as bench estimates, mounts and parts arrivals change.
Some visits have no edits. A new group of pieces joins midway through the
session.

In the adverse session each quote combines standing work with a new
bespoke proposal and a fresh set of workshop estimates. Minute-specific
cart times vary across the proposals. Exact queue repetition is unlikely.

## Reusing a ranking after its scores change

The specialist computes sixteen effective start times, one per bench and
fixture pair. All tickets in a group share that part of the calculation.
The remaining ticket-specific quantity is the latest on-time start,
equal to departure minus duration.

A fresh scan keeps the first eight positions in each band. Any ninth
position already has eight predecessors in its band. Scanning may stop
after eight band-six positions because later ties lose. Otherwise taking
the buckets in descending order gives the exact answer.

The eight most recent ordered ticket tuples are retained within the call.
An identical queue with identical effective starts can reuse its answer.
When a queue gives the same answer under two different sets of starts,
the specialist also records a certificate for later visits.

* Keep the eight winning positions, groups and latest starts.
* Split the other positions according to whether they precede or follow
  the last winner's position. For each side and group keep only the
  smallest latest start.

To check a certificate, recompute the eight bands and verify that the
winners remain in order, including ties. Let c be the new last winning
band. An earlier outsider must be strictly below c. A later outsider may
tie c. For c above zero the earlier limit on lateness is 10 times
(c minus one) minutes. At zero no earlier outsider is permitted. For c
below six the later limit is 10 times c minutes. At six later outsiders
are unrestricted.

Within a group, subtracting the smallest latest start from the current
group start gives the largest possible lateness on that side. Checking
these extrema therefore covers every outsider. These conditions are
necessary and sufficient for the old ordered positions to remain correct.
The winning bands themselves may have changed.

A general runtime can use this rule when it can establish a shared varying
term, a fixed per-item offset and a monotone output transform. It can
compare the transformed extrema directly. A different tie rule, a change
in queue order or a nonmonotone transform requires a new argument.

## Work and checks

The certificate examines eight winners and at most 32 outsider summaries.
Building it scans the queue, and even a cache hit can require linear work
to hash and compare the tuple. Retaining queues costs memory. A rotating
set of fresh proposals can leave the cache unused.

Run `python3 -B check.py` for fresh score evaluation and full stable
sorting on both streams. Each checked ordinary session had 33 repeat
visits in 40 frames. On seeds 1 and 2 respectively, 19 and 15 repeats
had different effective starts but unchanged winning positions. These
are reuse opportunities, including visits before a certificate exists.
Neither adverse session repeated a queue. The checks also cover a
hand-calculated panel and compare seven certificates against 729
combinations of start times around band boundaries.
