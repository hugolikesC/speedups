# Polling a customer support queue

A support dashboard shows the first 12 tickets from 2,400 stable ticket
slots. It polls every ten seconds for ten minutes. The change feed publishes
every thirty seconds. Each publication covers three to eight distinct
tickets. Internal notes can leave a score unchanged. Other updates close
tickets, move them into the priority queue or escalate them.

Scores equal 10,000 times the urgency tier minus the deadline in minutes
from a fixed starting point. The generated deadlines stay within a tier's
range. An earlier deadline wins within each tier. Using the same origin
for every deadline avoids rewriting unchanged tickets as time passes.
Inactive slots score -1,000,000. They remain eligible if a caller requests
enough positions to exhaust the active queue.

## Interface

`cases(seed)` returns one job containing initial integer scores, the page
size k and a sequence of batches. Ticket IDs are zero-based positions.
`special(initial, k)` makes an independent queue. Its `apply(batch)` accepts
absolute score replacements, at most one per ID, then returns a tuple of
the first k IDs by descending score and ascending ID on ties. Empty batches
also require a reply. The queue accepts arbitrary scores in the inclusive
range from minus one trillion to one trillion.

## Manual implementation

The first request applies any writes before selecting the page and up to
eight reserves. Selection uses a heap for a small page and a stable full
sort for a large one. Each retained entry is a pair of negated score and
ID, so normal ascending order gives the exact ranking.

The retained list contains every entry at or before a fixed cutoff in
that order. When all tickets fit, the cutoff includes the whole score
range. Keep the cutoff fixed while applying a batch. Remove changed entries
that used to qualify and insert any that now qualify using binary search.
If more entries qualify than fit, trim the tail and tighten the cutoff.
If fewer than k qualify, rebuild from the current scores. Otherwise the
first k entries are exact because every omitted ticket ranks behind them.

An empty poll returns the previous immutable tuple. If no changed entry
was or becomes at least as good as the previous last visible entry, the
page can also be reused. A fresh tuple preserves earlier replies when the
page changes.

For n tickets and capacity c, setup copies n scores. Selection takes
O(n log c) work by heap or O(n log n) by sorting. Each batch reads every
replacement once. For m potentially relevant changes and current pool size
p, list edits can shift O(m(p + m)) entries. When m(p + m) exceeds 4n,
the queue rebuilds instead. Frequent departures can also trigger repeated
rebuilds. State occupies O(n) space. A new page needs O(k) output space.

Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The checks compare every reply with a stable full sort, including ties,
empty polls, reserve exhaustion, a full page of 8,192 IDs, retained
answers and two interleaved queues.
