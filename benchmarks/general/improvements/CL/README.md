# Resume a parameter sweep at the first changed decision

A greedy algorithm can make thousands of decisions before the first one
that changes with a setting. Save the state needed to continue at that
decision. A stack of decreasing thresholds is enough to handle every
larger setting, including jumps across several thresholds.

This combines the comparison recorder's threshold sweep with the rival's
local edge caching and queue resets. The extra step is incremental replay
from selected checkpoints. The recorder starts a new scan for a new path.
The rival can reuse individual edges, but visits them from the start of
each path and replays an expired queue segment from its beginning.

## Why the stack works

Assume a pure calculation on fixed data. The setting enters decisions as
`q >= threshold`. The threshold can depend on earlier outcomes. Visit distinct
integer settings in increasing order and restore request order at the end.

On the current path a successful comparison stays true at larger settings
as long as its prefix is unchanged. A failure at 9 followed by a failure at
12 can never leave 12 as the first decision to change. A later failure at 5
can change first. Save a checkpoint only when the failed threshold sets a
strict record low, starting with a bound above every request. Equal failures
keep the earlier checkpoint.

For the next setting, the earliest failed test whose threshold is now met
must be a record low. Otherwise an earlier failure would also be met. Pop
all crossed records, newest first. The last record popped identifies this
earliest test. Every comparison before it has the same outcome by induction,
so its saved state and output prefix are exact. Discard the old suffix and
continue with the earlier records still on the stack. For example, after
failures at 9, 12 and 5, a jump from 4 to 10 crosses 5 and 9. Restart at 9.
If nothing crosses, share the entire immutable answer.

The technique also fits a fixed itinerary checked under several expense
caps. A booking fits when the cap covers the running spend plus its quoted
price. Saving the itinerary position, committed spend and length of the
accepted list permits the same replay, even when an accepted booking
changes which offers are considered later. Prices must stay fixed during
the batch. A discount computed directly from the cap would need another
argument for prefix validity.

## Specializations

* For greedy layout, each edge ends a line. Its threshold is the width
  needed to add one more box. Prefix sums and binary search find the end,
  always taking at least one box. When a cached edge expires, one more box
  fits. A single test of the following prefix sum often settles the new
  line without a search. Positive widths make the sums increasing.
* A trail edge ends at the first interior point whose squared distance
  exceeds the setting, or the forced final point. For an interior point
  that distance squared is the threshold. At expiration every point through
  the old destination is inside the new circle for this origin. Continue
  just beyond it, even on a looping trail. Both route variants keep one
  edge per visited origin and resume at the origin
  of the first changed edge.
* When a rejected load sets a record low, save the index immediately after
  the event, the proposed load and the rejection count before it. If this
  decision changes first, the arrival fits, so the proposed load is the
  correct post-event state. Service at least the largest capacity drains
  every possible load before the next arrival. The first scan discovers
  these independent segments as it goes. A segment with no rejections
  stays unchanged forever and leaves the active list. Retain the last
  segment's final load separately. Concatenate rejections in event order.

## Work and limits

For Q requests, U distinct settings and N records, forming the request
table and restoring order cost expected O(Q + U log(U+1)) under ordinary
hashing and unit-cost integer arithmetic. Live auxiliary space is O(N + U)
in addition to answers. Every checkpoint pushes once and pops at most
once. Truncating an output list can release each appended entry only once.

Let A count entries copied to newly constructed answer tuples and V count
visited route edges. Beyond request processing, layout costs
O(N + V + B log(N+1) + A) with B binary searches. Trail costs
O(N + V + D + A) with D squared distances. D is at most N(N−1)/2 since
each origin examines each candidate at most once. Queue costs O(N + S + A)
where S counts replayed suffix events. Each surviving segment contributes
a rejection. The previous rejection count therefore bounds the number of
segments checked per new answer. Both routes still copy complete changed paths.
Repeated requests share immutable tuples. Worst-case visits or queue
evaluations can still reach O(NU).

The table gives counts for seeds 1 and 2 in that order. Route counts follow
from subtracting the common prefix of consecutive distinct paths. A visit
includes a cache hit. Queue counts include the rival's separate 96-event
copy pass plus its segment replays. The checker counts input reads and
infers replay on copies from changed rejection lists.

| Work unit | Local caching rival | Checkpoint replay |
|---|---:|---:|
| Layout edge visits | 60 / 62 | 58 / 61 |
| Trail edge visits | 217 / 131 | 180 / 94 |
| Spread layout edge visits | 3337 / 3079 | 2111 / 1996 |
| Spread layout binary searches | 418 / 394 | 113 / 129 |
| Queue event visits | 560 / 512 | 244 / 224 |

A family with a long stable queue prefix separates the algorithms.
For m > k > 0, admit m units, then offer k+1 with no service.
Follow with m events each serving and adding one, then k unit arrivals
with no service. Query every capacity from m to m+k. All reject the second
arrival. Capacity m+j admits the first j of the k unit arrivals and rejects
the remaining k−j. With N = m+k+2 the rival replays N(k+1) events after
its copy pass. Checkpoint replay visits N + k(k−1)/2 events including setup.
Taking m = k² gives quadratic total work including outputs while whole
segment replay takes cubic work under the same cost model. At
m = 256 and k = 16 the checked event counts are 4658 for direct scans,
4898 for the unlimited-load index, 4904 for the recorder with fallback,
4932 for local caching and 394 for checkpoint replay.

Conversely, offer arrivals 65 down to 2 with no service at capacities
0, 1 and 65. The first scan saves 64 records. The jump to 65 pops all
of them and changes the very first decision. Replay visits 127 events
against the recorder's 128. Maintaining that stack is likely to cost
more than the one saved visit. The narrow layout also saves few visits.
Counts exclude sorting, hashing, stack operations, cache traffic and output
copying. They establish no elapsed-time ranking.

Run `check.py` with Python 3.10 or later, passing the original `trial.py`
and then `competitor.py`. It compares full replies and nested types for
both visible seeds, short exhaustive inputs, boundary cases and the two
queue families above.
