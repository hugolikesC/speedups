# Library retrieval runs for range interface AC

A closed-stack library dispatches a cart from the desk to collect a run
of books in request order. The estimate ends at the last pickup. It
excludes the return trip, queueing and congestion. Each run starts at
the desk even when it immediately follows another run in the queue.

The `width` operation models the cost of visiting each shelf after the
previous one. A byte identifies one of 48 shelf sections in six parallel
aisles. Row zero of the cost table represents the desk. Each other row
represents a starting section. A transition charges the walking distance
plus a handling cost of four to nine units at the destination. Changing
aisles requires walking to one of two cross aisles. Repeated visits to the
same section still incur handling.

## Traffic

Each ticket requests one to five books, often in the same subject aisle.
A query contains a token and two book offsets defining a half-open range.
The answer pairs that token with the estimated cost. Repeated tokens
retain their positions. An empty run costs zero.

* The ordinary job compares carts holding 30, 45 and 60 books on a day
  with 330 to 419 tickets. Each schedule packs whole tickets in order
  until the next ticket would exceed capacity. The token is the cart
  size. Adjacent runs within a schedule cover disjoint ranges. Different
  schedules cover the same queue with different boundaries.
* The adverse job asks for individual rush tickets scattered across
  a weekly queue of 1,650 to 2,099 tickets. Each of 35 to 52 requests
  carries its ticket index. Tickets can recur.

The original text example asks about fragments around a common editing
point. Here the full batch is known at dispatch, but runs that visit the
same book can be far apart in the request list.

## Specialist

`special` supports valid `width` jobs. It compares the sum of nonempty
range lengths with the span from the earliest start to the latest end.
If the sum is no larger, it scans each range separately. Otherwise it
builds cumulative costs over the span once.

For a nonempty range, subtract the cumulative cost through the first
book from the cumulative cost through the last. This leaves the internal
transitions. Add the desk cost for the first book. A single book therefore
costs exactly its desk entry regardless of its predecessor in the queue.

For Q requests, L requested books including repetitions and S books in
the enclosing span, work is O(Q + min(L, S)). The prefix list needs
O(S) space when built. Separate scans copy one slice at a time. The
length comparison ignores allocation and loop overhead, so slight
overlap may not justify a prefix list. The formula requires additive
costs with dependence on just the immediately preceding location.

Run `python3 -B check.py PATH_TO_TRIAL` with Python 3.10 or later.
The checks compare all four methods with independent sums on seeds
1 and 2, empty and repeated queries, boundary lengths and overlapping
ranges. They also verify output types and retained answers.
