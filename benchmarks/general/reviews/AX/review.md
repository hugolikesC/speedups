# A shared index can be arbitrarily too large

**Verdict — niche result.** The original budget rule works for a fixed
direct method and a single indivisible purchase. It loses by an unbounded
factor when demand touches a short prefix and the index can grow. On a new
editor workload, incrementally retaining compact summaries helped scattered
queries. Reapplying the budget inside each block usually added work.

## Test and alternatives

A snapshot is an immutable byte string of length N. Sixteen logical readers
take turns calling the same plan with tuples of offsets in [0,N]. At p,
return one plus the number of LF bytes strictly before p. Other bytes,
including CR, are ordinary. Return a tuple of plain integers in input order
including duplicates. Calls are sequential. A changed snapshot gets a fresh
plan. No method sorts queries or inspects future batches.

* **Direct** counts LF in the first p bytes without copying them.
  **Whole** charges max(0,p−1) against 2N+1, the price of reading all
  bytes and writing N+1 line numbers. It buys before the crossing query.
* **Growing** extends a dense prefix only to the greatest offset requested.
  **Cursor** counts forward or backward from the previous positive offset,
  falling back to the start when closer. **Breaks** extends a sorted list
  of line starts on forward progress and uses upper-bound search on returns.
* **Blocks** records a summary as soon as a scan reaches a new 64-byte
  region. Store the starting line and one mask with a set bit per LF.
  Counting the low r bits gives the exact increment through r bytes.
  The total overread beyond the furthest query is at most 63 bytes.
  Offsets up to two use direct counts.
* **Deferred** summarizes crossed regions but lets the final region wait.
  For a request r bytes into that unbuilt region it charges max(0,r−2)
  toward the region length plus two writes. One counter suffices. Moving
  beyond that region forces its scan and starts a new counter.

The general improvement is to preserve a reusable summary while traversing
a prefix and expand coverage only as needed. This requires a stable traversal
order and summaries that compose exactly. The mask is specific to counting
a binary predicate. Incremental indexing, rank with population count,
sparse line starts and ski rental are familiar techniques.

## Counterexample

Take N = m² and five shuffled passes over 1 through m. For m ≥ 6 the
avoidable direct work 5m(m−1)/2 reaches 2m²+1. Whole pays at least that
purchase price. Growing reads m bytes, writes m+1 slots and reads one
slot per offset. Even adding one size check per offset, it costs 12m+1.
The ratio diverges. This leaves the original two-choice bound intact.

## Evidence

Run `python3 -B independent.py` with Python 3.10 or later. Each pair below
gives logical accesses for fresh seeds 1747 / 9623. The synthetic text has
8192 bytes except for the two windows above. Batches contain 1–31 offsets.
Forward uses the same offset multiset as scattered, in sorted arrival order.

| Stream | Offsets | Whole | Growing | Breaks | Blocks | Deferred |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Scattered | 1024 | 33987 / 28185 | 18371 / 18405 | 18710 / 18947 | 11527 / 11523 | 11716 / 11620 |
| Forward | 1024 | 34368 / 34449 | 18371 / 18405 | 11426 / 11471 | 11649 / 11649 | 19994 / 19962 |
| Dense random | 8192 | 44136 / 44031 | 32765 / 32763 | 91080 / 92469 | 33022 / 33026 | 33180 / 33296 |
| Window m = 32 | 160 | 4540 / 4531 | 385 / 385 | 663 / 599 | 533 / 533 | 602 / 592 |
| Window m = 64 | 320 | 17236 / 17250 | 769 / 769 | 1575 / 1331 | 1013 / 1013 | 1069 / 1043 |

Direct used 4078792 / 4196015 accesses on scattered and 10400 on the
64-offset window. Cursor used 12107 / 12132 on forward. A single request
at offset 3 cost 3 direct, 71 with Blocks and 10 with Deferred. Deferral
limits unnecessary read-ahead but can repeatedly scan the same bytes.
Growing wins on the dense stream because it needs just one indexed read.
These comparisons do not select a winner using future traffic.

## Accounting and limits

The script reports payload (source bytes visited plus index slots read and
written) and total (payload plus metadata). Metadata counts explicit length
probes and persistent scalar loads and stores, including setup, budget
changes, advancing a cursor and updating the next line. All index writes
append one retained slot. There is no eviction. Input aliases require no
hashing. Common request reads and output writes add one each per offset.

For scattered seed 1747, Blocks used 8192 source visits, 2036 index reads,
256 writes and 1043 metadata accesses. It also set 268 bits and executed
1152 population counts. Growing retained 8162 slots. Logical cells are
equally weighted here. Arithmetic, shifts, branches, object headers, list
capacity, allocation and teardown are unpriced. Native byte counting and
Python loops can have very different costs. No runtime inference follows.

Every method was checked against an independent prefix oracle, including
empty batches, repeated offsets, reversed streams, all-LF, no-LF and CRLF
texts around 64-byte boundaries. Saved replies were checked after dropping
the plans. The script also checks the original payload bound and Growing's
exact accounting after every batch.
