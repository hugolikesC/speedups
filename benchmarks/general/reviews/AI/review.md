# A cache hit can save the wrong work

**Verdict. The original watch policy lost this transfer.** Across 2,104
ordered warehouse queries it started 228 fewer searches than a direct
solver, yet examined 1,171,873 edges against 340,218. Preparing a complete
distance row for a single nearby destination dominated the saving. The
useful result here is narrower. Saving a resumable search prefix in an
ordinary eight-entry LRU reduced edge inspections to 160,134. There is no
evidence here of a general elapsed-time improvement.

## Contract and competitors

On a fixed, finite, unweighted graph each request specifies a source and a
destination. Return the ticket number, both endpoints and exact distance in
arrival order, with -1 for unreachable destinations. Integer vertex IDs
already exist. Adjacency order is fixed. A new graph requires a fresh cache.

* Direct breadth-first search stops at first discovery of the destination.
  It reuses a queue and a distance array, clearing only previously touched
  vertices. This avoids a whole-graph reset for short trips.
* Full LRU and watch compute complete source rows on misses. LRU uses
  16 entries in an ordered dictionary. Watch uses eight two-slot FIFO
  buckets and up to four credits. A miss at zero pauses table access for
  16 requests. Only a repeat of the triggering key wakes it early during
  that pause. Other paused requests compute without admission.
* The **improvement** is to retain the search frontier and suspend at the
  first sufficient answer. Resume-watch and resume-LRU change only how a
  row is computed. A bypass also stops early. Resume-8 halves LRU capacity
  to account for the extra queue. Its eight distance arrays and eight
  queues together use as many vertex slots as 16 complete rows.

This is familiar lazy evaluation and incremental breadth-first search.
The reusable condition is that each answer becomes final at some point
along a common deterministic computation. Save its position, including
the next edge within the current vertex. If a fresh search for target t
examines e(t) edges, a source's uninterrupted residence examines exactly
max e(t) over targets requested during that residence. Each extension
traverses just the unseen suffix. Summing across residences and singleton
bypasses bounds edge inspections by direct search on **every** stream.
This argument fails if targets change the search order or earlier answers
can be revised. Mutable frontiers stay private. Replies contain integers.

## Differential experiment

Run `python3 -B independent.py` with Python 3.10+. Seeds 11 and 29 each
generate a 256-vertex aisle graph and four cold-start traces. The six
solvers share the input, with no hints about transitions. Every output
matches a separate layer-set oracle and is checked again after all solvers
finish. Additional tests cover all 64 loop-free directed three-vertex
graphs, empty requests, self loops, unreachable targets and repeated calls.

Edge inspections summed across seeds follow. One inspection reads one
neighbor and checks its distance. The two resumed LRU capacities tied
on these traces.

| Trace | Requests | Direct | Full LRU | Full watch | Resume-watch | Resumed LRU |
|---|---:|---:|---:|---:|---:|---:|
| Switch | 768 | 110,238 | 269,807 | 354,770 | 60,996 | 25,660 |
| Near | 512 | 512 | 319,751 | 319,751 | 512 | 512 |
| Cycle | 408 | 120,296 | 254,796 | 237,328 | 114,100 | 120,296 |
| Blind | 416 | 109,172 | 24,977 | 260,024 | 109,172 | 13,666 |

Switch alternates 32 trips from four origins with 32 first-neighbor trips
from fresh origins, six times. Near asks only for first neighbors from
unique origins. Direct wins on setup and avoids cache maintenance there.
Cycle repeats 17 origins, evicting every LRU entry just before reuse.
Resumed watch saved 6,196 edge inspections on that family.

Blind starts with four misses and repeats a fresh origin followed by
16 trips from four other origins. Watch inspects only the fresh origins
in its table. It reuses no answers on the 384 paused requests across both
seeds. Even the smaller LRU had 376 hits and only 40 starts in 416 trips.

## Setup, discovery and maintenance

Each solver starts empty eight times. The graph and request generation
and the 2,104 reply constructions are common. The following counts include
array initialization and recycling. Each discovery writes a distance and
a queue slot. Each reset reads a queued vertex and clears one distance.
Row reads include returning to a partially explored neighbor list.

| Solver | Starts | Row reads | Discoveries | Array slots initialized | Resets |
|---|---:|---:|---:|---:|---:|
| Direct | 2,104 | 137,376 | 155,867 | 4,096 | 155,211 |
| Full LRU | 1,392 | 353,242 | 356,352 | 358,400 | 0 |
| Full watch | 1,876 | 476,078 | 480,256 | 482,304 | 0 |
| Resume-watch | 1,876 | 115,227 | 130,160 | 59,392 | 120,664 |
| Resume-LRU | 1,392 | 65,108 | 73,031 | 65,536 | 63,536 |
| Resume-8 | 1,392 | 65,108 | 73,031 | 32,768 | 67,958 |

Both watch variants initialized 128 key slots and made 2,104 gate
decisions, 447 bucket probes, 736 slot comparisons and 1,657 anchor
comparisons. Each of 248 inserts shifted one entry, wrote a new pair and
updated the anchor. There were 140 evictions. Resumed watch can retain
16 cursors and a bypass scratch cursor. Full solvers share a build queue.

Each LRU made 2,104 dictionary lookups, 712 promotions and 1,392 inserts.
Evictions numbered 1,264 at capacity 16 and 1,328 at eight. Counts are
logical operations. Internal dictionary probes, allocator behavior and
interpreter costs are not equated with graph visits.

Against direct, Resume-8 saved 180,084 edge inspections but initialized
28,672 more array slots and added dictionary maintenance. Use it when
the saved traversal work covers those costs and checkpoints fit. For a
one-pass nearby scan use direct. These tests do not compare specialized
routing indexes or bidirectional search.
