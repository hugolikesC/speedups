# Defer ranking work when ties cannot change the winners

Run `python3 -B audit.py PATH_TO_SPEEDUPS` with the repository root as the
sole argument and assertions enabled. The script loads `speedups/ranking.py`
from that root. It leaves the implementation unchanged.

## Correctness audit

No mismatch was found in 5,075 valid batches per implementation. The
reference builds score buckets from scratch in increasing ID order and
concatenates them by decreasing score. The checks compare complete ordered
tuples, exact integer types, empty reads and retained replies. They also
check the reviewed index against the set defined by its stored cutoff.
That cutoff can remain valid after its original owner moves.

* On a table of 137 tied scores, three selected IDs range over all 27
  assignments of −1, 0 and 1. Every assignment transitions to every
  other assignment and back in reverse write order, at three choices
  of k and boundary IDs.
* A 257-entry trace removes the cutoff owner, grows the front through
  its trim threshold, then depletes it to exactly k and one below k.
  A separate trace cancels pending scores and promotes a smaller ID
  on a tie.
* Mixed updates include 8 and 9 replacements, sizes around a quarter
  of the table, full resets, signed powers of two up to magnitude
  2**4096 and biased samples. Cases include k equal to 1 and to n.
* Eighteen malformed batches per implementation check exception types
  and unchanged scores before and after initialization. Later demotions
  make previously losing ties visible.

## Why a second cutoff helps

The existing front includes spare candidates below the published winners.
With nine affected IDs the implementation can sort the entire front and
make a new answer tuple even if only spare candidates changed. Such work
can recur after every small batch.

Let the last winning ID be e and its score be s. An ID i ranks below
that winner if its score is less than s, or equal to s with i greater
than e. If every effective replacement starts and ends below this
boundary, the ordered winners are unchanged. The test needs both the
old and new positions. A demoted winner can expose a previously hidden
tie, and a smaller ID can enter without exceeding s.

The demonstration keeps the latest deferred score per ID. It cancels an
entry when its value returns to the indexed score. Until a possible winner
change, every pending ID remains a loser in both the index and the logical
table. The kth boundary therefore stays exact by induction. On a possible
change the wrapper merges the new batch with all pending replacements
and submits the resulting distinct IDs together. Intermediate answers
are already known and returned in order.

A selective variant also reads the existing reserve cutoff. In a batch
smaller than a quarter of the table that cannot change the winners, it
immediately forwards edits that stay below even the reserve. Those writes
leave the index membership and its cutoff unchanged. This avoids buffering
many edits the original algorithm already handles cheaply.

## Reproducible operation counts

All three streams begin with an empty read on 4,096 IDs. The counts include
that initial rebuild. Every reply in these additional 272 calls per engine
was checked against the reference.

| Stream | Method | Pairs validated | Full sorts | Front sorts | Sort key calls | New tuple slots |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Reserve ties | Original | 1,134 | 1 | 126 | 262,144 | 130,048 |
| Reserve ties | Either wrapper | 1,188 | 1 | 1 | 6,144 | 2,048 |
| Winner changes | Original | 1,134 | 1 | 126 | 262,144 | 130,048 |
| Winner changes | Either wrapper | 2,268 | 1 | 126 | 262,144 | 130,048 |
| Below reserve | Original | 1,025 | 1 | 1 | 5,120 | 1,024 |
| Below reserve | Deferred | 2,050 | 2 | 0 | 8,192 | 1,024 |
| Below reserve | Selective | 2,050 | 1 | 1 | 5,120 | 1,024 |

**Reserve ties.** The first 1,024 IDs score 10, the next 512 score 5
and the rest score 0. With k equal to 1,024, five groups of nine IDs
from 1,024 through 1,068 alternate between 10 and 5 over 25 rounds.
They always lose ties. The last batch drops IDs 0 through 8 to 5.
The answer then runs from 9 through 1,032. The original makes 126 sorts
of 2,048 entries after startup. Each wrapper processes all 1,134 edits,
peaks at 45 pending IDs, copies those 45 entries once and sends 54
replacements to the index on the final call.

**Winner changes.** On the same initial table, IDs 9 through 17 alternate
between 11 and 10 for 126 batches. Both wrappers add bookkeeping and
duplicate validation without eliminating a sort.

**Below reserve.** With k equal to 512 the first 512 IDs score 10, the
next 512 score 5 and the rest score 0. Sixteen batches of 64 distinct
losers from ID 1,024 onward drop to −1. ID 511 then rises to 11. Simple
deferral copies 1,024 pending entries and submits 1,025 pairs together,
triggering a full rebuild. Selective forwarding leaves zero pending IDs
and avoids that extra rebuild.

## Accounting and limits

The observer derives sort key calls from the reviewed branches, one key
per input ID to each sort. It checks that sampling, single-winner shortcuts,
incremental bisection and changes of membership during in-place sorts do
not enter these examples. It counts newly returned tuple slots by object
identity. Correctness depends only on values and exact types. Validation
counts include both wrapper and underlying checks.

Each wrapper also copies the initial score table, tests boundaries,
maintains a dictionary and constructs merged batches. For D pending IDs
and B current replacements, a flush requires O(D + B) temporary work
under ordinary integer and dictionary costs before ranking. D can reach n.
A stream of losing edits can trade repeated front sorts for linear work
in the number of replacements between flushes. The counts exclude sort
comparisons, list movements, allocation costs and audit instrumentation.
They establish no elapsed speedup.

The prototypes use private validation and index details of this source
revision. They assume one caller and immutable ordered replies. Integration
would need rollback for interruptions during wrapper bookkeeping and a
policy for bounding pending memory. Ordinary malformed calls were tested.
Injected allocation failures and concurrent use were outside this audit.
