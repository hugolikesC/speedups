# Building maintenance handover shortlist

A maintenance desk tracks 64 finish-work orders in each of 32 buildings.
The dispatcher wants the first twelve jobs to assign across the whole site.
A room booking can bring a paint touch-up forward. Once a crew finishes a
handover, the desk closes the job and another order can take its place.

`cases(seed)` produces one synthetic eight-hour shift. The desk opens with an
empty request and refreshes every ten minutes for 47 more polls. Each poll
has zero to four decisions on distinct orders. An order can appear again
in a later poll, and a review can leave its score unchanged.

The four priority bands run from routine touch-ups through scheduled room
refreshes and booked turnovers to urgent handovers. An open order scores
`1 + 30 * band + age` with bands 0 to 3 and waiting days capped at 29.
Age stays fixed for the shift. A closed order scores zero. It remains in
the ranking, behind every open order. Higher scores come first and ties
go to the smaller positional ID.

## Using the view

```python
from workload import special

desk = special((9, 9, 8, 6) + (0,) * 252, 2)
opening = desk.apply(())
assert opening == (0, 1)
assert desk.apply(((2, 10), (0, 8))) == (2, 1)
assert desk.apply(()) == (2, 1)
assert opening == (0, 1)
```

The single value in the dictionary returned by `cases(seed)` is a tuple
of initial scores, requested count and polls. Pass the first two values
to `special`, then pass each poll separately to `apply`. Each pair gives
an ID and its replacement score. The caller receives an immutable tuple
of the leading IDs after the entire poll. Each desk owns its scores and
receives only the current poll. The view accepts integer scores from
`-10**12` through `10**12` and any count from one to the number of orders.

## How the desk maintains the order

The desk copies the scores on construction and builds the first ranking
after the first poll. It keeps up to twice the requested number of leaders
in order, so a departure can usually be covered from the reserve. For
scores from 0 through 255 it can store one byte per job. To build a short
prefix it searches that array by descending score and then increasing
position within each score. Wider or negative integers use a list, with
a one-time conversion if necessary. A rebuild uses a stable sort when
the scores are in a list or the reserve would cover every order.

During a sparse poll the last retained pair of negative score and ID sets
a fixed cutoff. If the entire order is available, every legal pair qualifies.
The desk removes each qualifying old pair and inserts each qualifying new
pair by binary search. All unchanged jobs outside the reserve were already
worse than the cutoff. All changed jobs outside it finish worse than the
same cutoff. Thus the retained pairs still form an exact prefix. The desk
trims excess entries or rebuilds if fewer than the requested number remain.
During a sparse poll it can reuse the last reply when no insertion or
deletion touched the visible positions.

The score array takes linear space. Between polls the reserve and reply
take space proportional to the requested count. Unless storage must change,
an edit below the cutoff at both ends needs only a score update and
comparisons. Inserting or deleting a leader can shift the whole reserve,
and returning a changed tuple takes work proportional to its length.
Repeated demotions can force rescans. Byte searches can scan the array
once per score level. A poll covering at least a quarter of the jobs
skips individual list adjustments and builds once from the updated scores.
This threshold is a heuristic.

Run `python3 -B check.py` with Python 3.10 or newer. The check compares two
interleaved desks with fresh stable sorts, saves their replies, and checks
them again after later updates. It covers every transition between binary
scores on three selected orders, boundary ties, empty polls, dense
replacements and signed scores through both permitted extremes.
