# Previewing pickup shots after a render queue edit

A studio wants to know which proposed shots could finish first after an
editor changes a reel. Each quote assumes that only that shot joins the
queue. Previewing a shot reserves no capacity.

## Reading a queue

Each render lane starts cold. Its queue is a byte string of frames.
Letters A, B and C select background plates 1, 2 and 3. Rendering a frame
costs 2, 3 or 4 work units respectively. Loading a different plate costs
another 8, 12 or 16 units for the incoming plate, including its first
load on a cold lane. A dot marks an approved frame that takes no work
and leaves the plate in memory. State 0 means no plate is loaded.

For example, `A.BA` costs 35 units. Approving the B changes the queue to
`A..A` and drops the cost to 12. The edit saves the load of B and the
reload of A, even if thousands of approved frames separate the letters.

## Quoting the next shot

The input pairs a tuple of initial queues with a tuple of revisions.
Each revision gives a zero-based lane, start, end, replacement bytes and
a tuple of proposals. The half-open byte range refers to the latest version
of that lane. Equal offsets insert bytes. An empty replacement removes the
range.

Each proposal gives distinct home and partner lane indices, a plate number
and a positive frame count. If the home lane ends with the requested plate,
keep the shot there. Otherwise include the load cost at home. A partner
already holding that plate can take the shot if its queued work plus five
handoff units is strictly less than the home estimate. Add the shot's frame
cost on the chosen lane.

Each reply gives the edited lane, final plate, queued work and all quotes
sorted by projected finish, then by zero-based proposal position. Each quote
includes those two values and the chosen lane. Duplicate proposals keep
their positions. Edits take effect even when nobody asks for a quote.

## How the two operations interact

One weighted `scan` per lane tracks the resident plate and total work.
Explicit edits let it reuse unchanged stretches when their incoming state
is known. After each edit, both values replace fields in a single `watch`
before it quotes the proposals. A quote reads the partner's plate only on
a home miss and the partner's work only on a plate match. Changes outside
those reads can leave a saved quote valid.

The direct path also keeps summaries for untouched lanes. On the edited
lane it removes dots, counts frames and charges for the first load and
each adjacent change of plate. Each distinct-letter pair cannot overlap
itself, so separate byte counts capture every change.

Both streams start with eight lanes and request 40 quotes after each of
18 edits. Local revisions retain proposals for six edits at a time.
Turnover replaces a whole reel and refreshes proposals on every revision.
Initial scans, index maintenance and tracking reads can outweigh simple
byte counts and arithmetic. A new incoming state can require scanning an
unchanged suffix. Both paths still assemble and sort every reply.
