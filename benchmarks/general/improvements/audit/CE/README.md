# A finished transcript search can keep impossible searches alive

The ordered lookup implementation passed 6,632 independent cases. The
largest avoidable cost I found comes from sharing a single stopping bound
among searches for ordered word sequences. One extra request that finishes
on the very first row can keep a large batch running to the end.

## An unrelated one-word request

Make a transcript with eight copies of `ready` followed by 120 copies of
`x`. Use the row number as the timestamp. Start 40 searches at row zero.
Each needs 120 copies of `x` followed by a different integer key. All 40
need 121 rows, so their first match must be at or before row 7. None can
succeed after the first eight rows.

Now add a request for `ready` at offset zero. It returns `(0,)`. The
other 40 replies stay empty. The work changes considerably.

| Search batch | Shared bound, rows read | Shared bound, word advances | Individual deadlines, rows read | Individual deadlines, word advances |
|---|---:|---:|---:|---:|
| Long requests alone | 8 | 0 | 8 | 0 |
| With the one-word request | 128 | 4,801 | 8 | 1 |

The shared-bound counts follow from the implementation's loops. The audit
counts the individual-deadline operations as it runs. Both columns omit
setup and result construction.

For N rows and L words still needed, the exclusive stopping bound for one
search is N − L + 1. The implementation keeps an upper bound across the
batch. With only long requests the bound stays at 8. The short request
raises it to 128, and matching row zero increments it again. Completing
the short request leaves that bound in place because other searches are
still waiting. Every subsequent `x` advances all 40 long requests. They
hold 4,800 timestamp references just before the batch ends, all for
searches already known to be impossible by row 7.

More generally, put s + 1 filler rows before the common word and ask for
N − s words in each of Q long searches. The extra request adds
1 + Q(N − s − 1) advances when N is at least s + 2. Even exact duplicate
removal would leave these distinct requests. Even in a single forward pass,
one row can advance every pending search.

## Expire each search after its last legal row

The audit implements a second index alongside the queues keyed by next
word. Its keys are the last rows on which a pending search can advance.
Each active search has one entry in each index.

1. With L words needed, schedule expiry after processing row N − L.
2. Detach the matching word's batch before advancing it, so repeated
   words require separate rows. Cancel each matching search's expiry.
   A search that still needs words receives a deadline one row later.
3. Remove any searches still due on this row from their word queues and
   release their partial timestamps. Skip to the next activation if the
   queues are empty.

The expiry rule is exact for this length test. After processing row N − L,
only L − 1 rows remain. A match on the deadline itself is legal, which is
why matching happens before cancellation of overdue searches. Earliest
subsequence order and output slots are unchanged.

The larger example with the short request needs 41 registrations and 40
expirations in addition to the eight row reads and one advance. With
ordinary dictionary and set costs, each activation or successful advance
adds constant expected maintenance work. Each search can expire only once.
The prototype also sorts distinct start offsets. When most searches finish
successfully, the extra lookups and removals can outweigh any savings.
Searches that fail on the final row can retain many partial timestamps.
Constructing or loading long input sequences can itself be
expensive and is outside these loop counts.

The same issue arises when matching many inspection procedures against a
fixed manufacturing event log. If each remaining step needs a separate
event, the number of events left can rule out an incomplete procedure.
That reasoning needs a known end and a one-event-per-step requirement.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the original and
reviewed implementations in that order. The audit checks full nested
values, exact types and order against independent references, then checks
14,856 saved replies again after all calls.

* 1,757 dependency cases use reverse declaration lookup and a separate
  breadth-first pass by level. They cover duplicate declarations, missing
  roots, cycles and mixed integer and string keys.
* 3,283 picking cases rescan a stock ledger for each order. They include
  interleaving, partial lots, ties across numeric types and large quantities.
* 1,592 transcript cases scan one query at a time. They include exhaustive
  short binary tables, reversed and paired requests, exact final-row matches,
  empty patterns, distant offsets and four sizes of the interference example.
  The deadline prototype is checked on every transcript case.

No disagreement was found in these bounded tests. The counts establish a
specific avoidable cost and do not predict elapsed time.
