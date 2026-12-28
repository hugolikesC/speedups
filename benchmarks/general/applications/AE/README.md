# Floor refinishing priorities

A facilities desk keeps a shortlist of 40 floor zones for refinishing
inspections across 24 office buildings. Each building has ten floors of
twelve zones. A zone's zero-based position in the original list is its
permanent ID. The score is eight times the observed wear grade (0–5),
plus three times the traffic forecast (0–4), plus whole weeks since the
last refinishing. Larger scores rank first. Equal scores favor smaller IDs.

The initial ages span zero to 51 weeks. Initial wear is the age plus a
random integer from 0 to 19, divided by twelve and rounded down, capped
at five. Each forecast varies by up to one grade around the zone's usual
traffic level. This is a synthetic planning rule. It does not schedule
crews or consolidate work by building.

## Requests

Each job contains the initial scores, the shortlist size and 50 batches
covering five working weeks with two reports per day.

- A floor inspection replaces scores for 1–12 distinct zones. Refinishing
  resets wear and age. Other observations can move wear by one grade in
  either direction or confirm it.
- Four weekly refreshes advance all ages and update the usage forecasts.
  Each supplies all 2,880 scores, even if a particular score stays the same.
- Five end-of-week reports have empty batches and still require a reply.

Each pair supplies an ID and a replacement score. Apply the entire batch
before returning the ordered tuple of IDs.

## Manual implementation

The index keeps a sorted list of IDs for each retained score. At setup it
groups all scores, visits groups from highest to lowest and retains enough
to cover twice the requested count when possible. It keeps the entire final
group so ties at the boundary remain exact. The full score array is always
current.

Sparse edits use binary search to remove or insert IDs above or at the
retained score floor. If neither the old nor the new score reaches the
last published score, that edit cannot change the reply. If fewer than the
requested number of candidates remain, the index rebuilds from all scores.
For batches touching at least an eighth of the zones, it regroups by scanning
the updated array, initially filtering by the previous floor. If that filter
leaves too few candidates, it repeats the scan without it.

A rebuild groups n scores and sorts at most d distinct scores, taking
O(n + d log d) expected work and O(n) storage. A sparse edit can shift an
entire tied group. Publishing sorts the retained score levels and copies
the requested IDs. Large ties, frequent drops below the floor and nearly
unique scores can reduce the value of this approach.

Run `python3 -B check.py` here with Python 3.10 or newer. The reference
performs a stable full sort after every request, including empty ones.
