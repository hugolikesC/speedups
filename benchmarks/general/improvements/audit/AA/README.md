# A clipped queue can settle before the end of an arrival batch

The reverse scan shares one clipped translation across every start of a
queue. It also searches for a point where all queues must be empty. A long
arrival batch buys one extra row of that search per 64 bytes **before** an
exact count for a queue. When the batch already contains enough arrivals
to force the final answer, that policy can spend work on both the full
batch and the entire preceding history.

## A family with a short proof

Take two queue IDs, 5 and 231, capacity seven, and four requests in order.
The starting pairs are (5, 0), (231, 6), (5, 7) and (231, 6). Of N rows,
the first N − 3 are idle. The last three act as follows.

1. Serve two after a batch of 64N bytes. The first eight bytes alternate
   between the two IDs. All remaining bytes refer to another queue.
2. Add five arrivals to each requested queue with no service.
3. Serve three with no arrivals.

The first batch leaves at least two items in each queue. Five more force
seven, and the final service leaves four. The first batch alone cannot
eliminate the difference between starting empty and starting full.

The common drain search cannot succeed. The last row contributes only
three against capacity seven. The previous row could have ten arrivals
for one queue and cancels that progress. The long batch also admits a
positive increment. The initial search reads 16 bounds. The first exact
scan reaches the long batch and pays for all N − 16 remaining bounds.
The two distinct keys each need three exact rows. Caching their profiles
does save the two repeated scans.

## A bounded alternative

The optional `screen` function in `audit.py` takes the last four rows and
starts each distinct requested ID with the interval [0, C]. For each batch
it counts that ID in the first 64 bytes or the entire batch if shorter.
With h known hits and u unread bytes the count lies in [h, h + u]. Add
the lower and upper counts to their respective endpoints, subtract service
and clip each endpoint. Both addition and clipping preserve order, so
induction keeps every actual state in the interval. If all intervals finish
as singletons, expand the answers in request order. Otherwise return
`None` and use the ordinary solver. The audit runs the submitted solver on
every job even when the screen succeeds.

The following counts came from the same jobs with tuple and byte subclasses
recording indexed row reads and the sum of byte ranges supplied to
`count`. The assertions also check the answers on plain tuples and bytes.
These are logical input spans, independent of how a runtime implements
counting. The four screen rows are fetched once and shared across the keys.

| Rows | Submitted row reads | Submitted byte spans | Screen row reads | Screen byte spans |
| ---: | ---: | ---: | ---: | ---: |
| 64 | 70 | 8,212 | 4 | 148 |
| 256 | 262 | 32,788 | 4 | 148 |
| 1,024 | 1,030 | 131,092 | 4 | 148 |

The submitted method uses N + 6 indexed reads and 2 × (64N + 10) bytes
in count ranges. The screen uses 2 × (64 + 10) bytes. For Q requests
and U distinct IDs its extra work is bounded by four row fetches, at most
256U byte positions, interval arithmetic, a dictionary of up to U entries
and O(Q) request and output work. Input construction is excluded for both.

Move one arrival of ID 5 from the front of the long batch to its last
byte. The full answer stays the same. Replace only that last byte with an
unrequested ID and the first reply falls from four to three. The two inputs
share every sampled byte. The screen correctly abstains on both. A failed
attempt adds work, especially with many rare IDs. A practical integration
could try this test only when a long batch occurs in the small terminal
window, before allocating its extra search budget. The same reasoning
applies to bounded warehouse stock when partially counted receipt logs
give safe bounds on possible incoming quantities. Coupled inventory and
observable intermediate movements need additional reasoning.

## Reproduction and coverage

Use `python3 -B audit.py ORIGINAL_FILE IMPROVED_FILE` with the two source
files in that order. A separate forward reference counts arrivals by
iteration and uses quotient and remainder for exposure rounding and line
wrapping. It compares complete replies with both implementations, including
integer and tuple types, duplicates, order and retained replies.

The audit covered 6,657 jobs and 47,508 ordered values with no disagreement.
It enumerates every sequence over six row choices through length four for
queues and length three for exposure and wrapping, at capacities one to
three from every start of two keys. Additional cases cover no requests,
single requests, delayed drain proofs, reversed requests, byte and probe
boundaries, exposure palettes, wide integers, sign changes and generated
queue batches with seeds 1 and 2. The screen certified 3,953 nonempty
queue jobs. This includes exhaustive tiny cases and is unsuitable as a
prediction of the hit rate on production logs.
