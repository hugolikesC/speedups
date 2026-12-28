# Ordered schedules with changing start times

**Verdict — niche result.** The original state cache lost on recut schedules.
It made 493 page probes with zero hits over 64 requests. Replacing concrete
state transitions with compact functions of the incoming state removed that
dependency. A sparse range index then beat the bounded window on both item
visits and job arithmetic. The best representation depends on which ranges
repeat and which summaries fit.

## Transfer to a different application

One immutable source holds 16,384 jobs. A request gives an initial time and
an ordered list of half-open source spans. Schedule every occurrence, including
duplicates, on one machine. A job with release r, length p and due date h
finishes at max(t, r) + p. Return final time and maximum signed lateness
over the jobs. No jobs return the initial time and no lateness.

For each nonempty interval cache four integers (d, f, u, v). Its finish is
max(t + d, f) and its worst lateness is max(t + u, v). A single job gives
(p, r + p, p − h, r + p − h). Following it or any longer interval by
(e, g, w, z) gives

    (d + e, max(f + e, g), max(u, d + w), max(v, f + w, z)).

Substitution proves the formula. Apply operators in source-span order,
feeding each finish to the next operator and taking the maximum lateness.
Swapping jobs can change both outputs. For example, from time zero the jobs
(10, 1, 11) then (0, 2, 2) give (13, 11). Reversing them gives (11, 0).

This improvement requires a small exact transfer function closed under
ordered composition. Examples include affine transforms and finite-state
transition tables when the state space is small. An arbitrary callback may
have no practical representation of this kind. The ingredients are familiar
max-plus scheduling recurrences, memoization and segment trees.

## Competitors and setup

* **Direct** simulates jobs in each requested interval.
* **Frozen** runs the unchanged prior cache with one source, one lane, 32
  rows and 64 jobs per page. It wraps the source once per stream and adapts
  one descriptor per span without copying jobs. It needs an exact incoming
  time match.
* **Exact** compiles whole intervals on demand with a 32-entry FIFO keyed
  by both bounds. One interval can cover the entire source.
* **Tree** precomputes all complete pages and their binary ancestors.
  **Demand** builds the same operators lazily in an integer-keyed dictionary.
  Both may use space proportional to the source. A query takes the largest
  aligned subtree fitting the remaining range, proceeding left to right.
* **Capped** limits Demand to 32 FIFO records. **Pages** uses the same budget
  only for leaves. Operator records hold four integers plus indexing overhead.
  Equal record counts do not imply equal memory.
* **Window** retains the two-touch idea. It builds a local operator tree
  for up to 32 overlapping pages after a second sighting. A recently reused
  window gets a reprieve. It holds at most 64 array cells and one trial
  interval. Fringes and work outside the window run directly.

All methods see the same requests sequentially with fresh empty caches per
stream. Common input generation, oracle work and saved test replies are
excluded. Every index build, including the eager tree, is counted.

## Results

Each cell shows **job visits / value operations**. Recut combines both seeds
with 64 requests and 156 spans. Other columns show 32 requests each, with
identical counts on both seeds.

| Method | Recut | Sliding | Disjoint pairs | Fixed repeat | 33-page repeat |
|---|---:|---:|---:|---:|---:|
| Direct | 127084 / 508272 | 65536 / 262112 | 65536 / 262112 | 65696 / 262752 | 67584 / 270304 |
| Frozen | 127084 / 508272 | 65536 / 262112 | 65536 / 262112 | 6176 / 25602 | 67584 / 270304 |
| Exact | 125948 / 881792 | 59392 / 415756 | 16384 / 114784 | 2053 / 14495 | 2112 / 14908 |
| Tree | 43820 / 278442 | 16384 / 116022 | 16384 / 115832 | 18592 / 125304 | 16384 / 115992 |
| Demand | 14956 / 74494 | 16384 / 115966 | 16384 / 115776 | 4192 / 23572 | 2112 / 15188 |
| Capped | 78636 / 521850 | 27136 / 191766 | 32768 / 231424 | 4192 / 23572 | 2112 / 15188 |
| Pages | 14956 / 80293 | 19456 / 140064 | 32768 / 232416 | 4192 / 27524 | 67584 / 474112 |
| Window | 20332 / 94799 | 56320 / 258224 | 65536 / 362416 | 6176 / 31483 | 6144 / 30963 |

The recut workload varies the start time, trims endpoints, swaps the order
of subranges, deletes a middle piece and inserts duplicate overlapping spans.
Initial times exceed releases here to stress persistent state differences.
Fixed repeat and separate low-start checks exercise binding release times.
Sliding advances by eight pages. Disjoint pairs visit each of eight windows
twice before moving on and then repeat the cycle.

A value operation is an integer addition, subtraction or pairwise maximum
on job values. From the printed counters the exact count is
`4 raw − calls + 7 compiled − 4 builds + 8 merges + 4 takes + joins`.
The first job of each scan needs no prior lateness comparison. A three-way
maximum counts twice. Indexing, cache work, allocation and dispatch are
separate. These counts do not measure elapsed time.

### Discovery and maintenance on the 64 recut requests

All methods inspect 156 descriptors. Direct makes 156 scans. Frozen makes
681 scans, tests 124 eligible spans, bypasses 90 overlaps after conflicts,
initializes 59 rows, writes 493 times and replaces 434 populated rows.
Exact makes 156 tuple-key lookups, 140 writes and 76 evictions.
Tree initializes 1,024 cells over two runs, writes 1,022 nodes and reads
1,020 child slots. Demand performs 672 integer lookups and stores 108
operators across the two runs. Capped makes 2,066 lookups, 1,800 writes
and 1,736 evictions. Pages makes 1,813 lookups, 61 writes and zero evictions.
Window records two trials, allocates 128 cells, reads 124 child slots,
writes 110 nodes and applies 407 nodes. All tree variants check the 156
intervals for complete pages. The sparse lookup count is takes plus child
reads. Each stored dictionary entry also incurs an insertion. No input
contents are hashed or sliced.

### Limits and counterexamples

On recuts Pages saves 427,979 value operations against Direct. That saving
must cover its 1,813 page lookups, 61 builds and insertions, range arithmetic
and extra dispatch. With a 33-page scan and 32 FIFO slots, every next page
has already been evicted. Pages gets zero hits in 1,056 probes and does
474,112 value operations against 270,304 direct. Exact stores one interval.
Window also loses on disjoint pairs, with 16 admissions and 960 cells
released. On a known one-pass stream, skip compilation. If an entire interval
recurs, try a single interval operator first. Neither policy knows future
reuse in a general stream.

Run `python3 -B independent.py` for the standalone comparison or pass the
directory containing the original `experiment.py` as its sole argument to
include Frozen. Data seeds are 37 and 83, with cut seeds 47 and 93. Each
method checks 714 full replies after later requests and engine destruction,
including empty requests, reversed and duplicated pieces and every offset
through one page boundary. The oracle executes jobs individually.
