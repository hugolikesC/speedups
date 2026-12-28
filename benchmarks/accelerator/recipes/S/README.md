# Workshop kit requests and tool reservations

A community workshop prepares kits in priority order before a session.
Each kit needs blanks from one bin and a fixed number of minutes on one
tool. Desks submit revised counts. Each revision produces a complete draft
pick list and booking board. Only confirmed earlier bookings take time
away from the next draft.

The payload is `((window, plan), frames)`. The window is in minutes. Plan
rows are `(job, bin, tool, blanks_per_kit, minutes_per_kit)` in priority
order. A frame contains complete byte sheets with LF lines such as

```text
request K-007 = 4 kits
stock A2-PLY = 7 blanks
booked DRILL = 35 min
```

The sheets are trusted. Headers are ignored. Identifiers use uppercase
ASCII letters, digits and hyphens. Each frame includes each job request,
bin count and tool booking exactly once, even when the count is zero.
The set of fields and the priority plan stay fixed as quantities change.
Job codes are unique. A booking is the occupied prefix of the session,
between zero and the window length.
Counts are nonnegative, per-kit requirements are positive and graph
values fit signed 64-bit integers.

Each job takes as many whole kits as its request, remaining stock and
remaining tool time allow. For example, if the job above goes first and
needs two blanks and ten minutes per kit in a 60-minute window, it can
make two kits. It pulls four blanks and reserves minutes 35 through 54.
Later jobs see three blanks and a tool available from minute 55.

Both paths return every board in order. A row is
`(job, bin, tool, made, waiting, pulled, start, end)`. The booking excludes
its end minute. A zero allocation has equal start and end. The rule
honors the supplied priority even if another order could fill more kits.

The ordinary path uses regex `findall` and fresh dictionaries. The
integrated path sends the same sheets through `search`. Unchanged sheets
can reuse matches, and equal row values need no graph edit even when
their byte offsets shift. The first snapshot initializes `graph()`.
Each job computes a kit count, pull quantity, remaining stock, waiting
count and finish minute. The next user of a bin or tool depends on the
previous user's remaining stock or finish. Unchanged intermediate values
can stop further updates.

The local stream revises a few counts per draft. Turnover supplies fresh
desk totals for successive sessions. Building the graph, materializing
matches and assembling every output row can dominate simple arithmetic,
especially when most sheets change.
