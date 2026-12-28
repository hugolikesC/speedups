# Reuse work before preparing the input

A screen, export or report may contain many rows that ask for the same
calculation. Even when a cache rejects a result, one of the current rows
may still have it. Keep a bounded list of those row numbers and check the
row's current input code before taking its answer.

In a deliberately favorable rotation of two groups of 17 codes, this
method ran each of 34 distinct calculations once across 4,704 output
positions. A dependency index alone ran 192. An LRU cache of 17 results
before preparation ran 113. A larger LRU and a directory of current rows
also reached 34. These are operation counts. No elapsed time was measured.

## Reproduce

```sh
python3 -B experiment.py
python3 -B experiment.py --csv
python3 -B check.py
```

Use Python 3.10 or later with the standard library. The demonstration checks
all ordered output lists against full recomputation. The CSV gives separate
initial and cumulative counters. Subtract initial additive counts to isolate
updates. Read peak and retained byte counts directly from each row.

## Exact interface

```python
from experiment import Plan, Work, outputs

plan = Plan(lambda x, y: x + y, lambda k: str(k).encode(), (lambda b: b"#" + b,))
work = Work()
answers = list(outputs(plan, [2, 3, 5], [(0, 1), (2, 0)], [[(0, 4)]], work=work))
assert answers == [[b"#5", b"#7"], [b"#7", b"#9"]]
```

Sources are plain integers. Each job is an ordered pair of valid source
indices, with duplicates allowed. Jobs stay fixed. A frame is an ordered
batch of source replacements. Later writes to the same index win. The
initial answer and every subsequent answer are fresh lists in job order.
Callers may keep or change those lists. Equal bytes are interchangeable.

A fixed, pure, total selector maps the two source values to a compact
nonnegative integer. The examples use a quantity and a binary variant,
encoded as `2 * quantity + variant`. That code is the **entire input** to
`prepare`. Every later stage consumes only the preceding immutable bytes
and returns immutable bytes. The plan and all captured data stay fixed for
one run. Any changing setting must be a source or start a fresh run.
Object identity, side effects, exceptions and undeclared reads are outside
the contract. The counters include every selector call. Use a positive
integer capacity and a nonnegative per-entry byte limit.

## How reuse works

1. Build reverse lists from source indices to jobs. Apply the whole frame
   first and queue each touched job once. If its selected code is unchanged,
   its stored bytes remain correct.
2. Probe a FIFO directory of at most K exact codes and their finished values.
   A hit sets one reference bit. On a full-cache miss inspect just the oldest
   entry. An unmarked entry leaves. A marked entry gets its bit cleared and
   moves to the back. In that case the newcomer skips admission.
3. For that rejected newcomer, remember its code and output row in a second
   FIFO directory of at most K links. A later primary miss removes the link
   and reads the row only if its stored code still matches. A valid answer
   can itself be admitted or linked again. A stale link provides no result,
   but it proves the rejected code was requested again. When admissions
   are enabled the recomputed result can displace a marked entry on retry.
4. After 2K consecutive misses, pause admissions for up to 2K more misses.
   Both directories remain readable. Any hit ends the pause. Oversized
   values are returned without retaining a cache entry.

For correctness let F be preparation followed by all stages. Every resident
entry holds F of its tag. Each live row always pairs its stored code c with
F(c) between job updates. During a frame some rows still hold their old pair.
Even a pending row can supply F(c) when the tag matches. A row that changed
away from c and back is also safe. Every cache miss without a validated
answer runs F. Updating the row restores the invariant. After processing
the queue all rows correspond to the final source values. This also shows
why a row number alone is unsafe. With K equal to 2, warm codes 1 and 2,
write 3 then 4 into row zero, then request 3 elsewhere. A saved link for 3
now points to the result for 4.

## Comparisons

All methods run the same pure transformations. The examples render a
return notice through markup conversion, turn a level into a dithered
monochrome gauge and derive four-hour staffing blocks from an hourly demand
profile. The pipelines have six, five and six stages after preparation.

| Method | Work allowed |
| --- | --- |
| full | Render every job directly for every answer |
| delta | Index changes and keep the most recent result per row |
| late | Add LRU lookup on the fully prepared bytes |
| early | Use LRU on the compact code before preparation |
| double | Give early LRU room for twice as many results |
| current | Remember only the latest owner row for each of up to 2K codes |
| chance | Give a referenced resident one chance to survive an eviction |
| links | Add validated row links for rejected admissions |
| retry | Give stale-link requests priority over a protected victim |
| bounded | Add the admission pause |

Each comparison starts empty. K is 17 and the per-entry byte limit is
512. A late entry is charged for both its byte key and its result. Every
sample entry fits. All methods except full receive the same incremental
index. The two larger directories make the cost of extra tags visible.

In the rotation called `cohorts`, 96 rows share a switch and 96 separate
quantities. Two quantities change per frame for 48 frames. Initially 17
codes recur. Updates alternate groups of 17 new and 17 original codes,
stopping after 96 changes. All three applications share this access pattern.
The exact preparation and stage counts are as follows.

| Method | Preparations | Notice stages | Gauge stages | Staffing stages |
| --- | ---: | ---: | ---: | ---: |
| full | 4,704 | 28,224 | 23,520 | 28,224 |
| delta | 192 | 1,152 | 960 | 1,152 |
| late | 192 | 678 | 565 | 678 |
| early | 113 | 678 | 565 | 678 |
| chance | 68 | 408 | 340 | 408 |
| bounded, current or double | 34 | 204 | 170 | 204 |

For the gauge, late supplied 24,576 prepared bytes to key lookups. Early
produced 14,464 prepared bytes. Bounded produced 4,352 and keyed on integers.
Its 34 preparations split into 17 initial and 17 later. It installed 192
dependency edges, visited 96 edges during updates and selected 192 codes.
It made 192 primary probes, set 124 reference bits on hits, made 50 link
checks and borrowed 34 results. It admitted 17 values, rotated 51 protected
victims and wrote 51 links. Every method still emitted 4,704 references.

The combined notice trace follows that rotation with 48 changes alternating
between two new codes in one row. Across 9,312 output positions, delta
issued 240 requests. Early LRU prepared 115 times, current owners alone
82, second chances alone 80 and links 46. Two stale-link promotions cut
that to 38 preparations and 228 downstream stage calls. Double LRU used
36 preparations. Its peak logical charge was 3,067 bytes against 1,522
for bounded. Neither figure measures total heap use.

## Sensitivity and losses

The independent `traffic` inputs use six switches shared by groups of 16,
two individual writes per frame and a group switch every twelfth frame.
The notice favors six common durations. The gauge draws from 256 levels.
Staffing uses 44 possible demand levels. Each generator uses seed 37.
These are synthetic examples, with this single draw per application.

| Preparation calls | delta | early | double | current | bounded |
| --- | ---: | ---: | ---: | ---: | ---: |
| Notice traffic | 245 | 75 | 63 | 74 | 64 |
| Gauge traffic | 254 | 246 | 239 | 239 | 240 |
| Staffing traffic | 253 | 181 | 115 | 126 | 144 |

The gauge saves only six preparations against early LRU. The staffing
case favors the larger index, and prioritizing stale requests costs one
extra preparation against the 143 with links alone. The regular traces
show what specific reuse patterns permit. They do not estimate typical
savings.

- In `mixed`, batches of 20 one-off codes alternate with 12 familiar ones.
  With K equal to 17, bounded uses 68 preparations against 92 for early.
  Its 50 link checks yield no borrowed values here. With K equal to 8,
  bounded loses with 104 against 92. The check script sweeps five capacities.
- In `fanout`, one switch out of 97 sources changes each frame. Every
  output changes code. All methods prepare 1,248 times. Pausing avoids
  612 admissions, while 1,248 probes and the reverse index still cost work.
  Full recomputation is preferable for this pattern.
- In `arrival`, 34 distinct misses precede a recurring new set. Pausing
  discards useful opportunities and takes 85 preparations against 51 for
  early and links. When the same burst instead revisits resident entries,
  the pause ends on the first hit and bounded uses 34 preparations.
- In `undo`, two codes alternate in a single row. The directory of live
  owners has lost each old result by the next request. It prepares 49 times
  against three for bounded and early.

## Costs and applicability

For S sources and W jobs, the incremental setup takes O(S + W) metadata and
stores two edges per job. Per frame charge all source writes, visits to
their outgoing edges, one selection per distinct dirty job, one lookup per
changed code and W output reference writes. A duplicate write can visit
edges again. With ordinary small integer keys, cache operations take
expected constant time. Each miss inspects at most one eviction candidate.
Additional cache space is O(K) metadata plus at most K times the byte
limit in resident results. The current output rows, transient work and
any answers kept by the caller also take space.

Byte counters sum lengths of values returned at the indicated boundaries.
Key volume counts bytes presented to a lookup. Python may cache hashes,
share allocations or copy data inside a callback. The counts cannot
estimate physical memory traffic. Retention charges each entry separately
even if the same immutable object is already a live output. It excludes
Python object headers, dictionary space and the output rows.

Against delta, reuse pays when the total cost of the skipped preparations
and stage calls exceeds all probes, link checks, tag comparisons, queue
operations, counters and retained storage costs. Against early LRU, compare
the actual calls saved on each side and the difference in maintenance.
Cheap callbacks and expensive selection can leave little room for savings.
An expensive code derived by serializing a payload would reintroduce the
cost this design aims to avoid. If distinct codes prepare identical bytes,
late LRU can share downstream work that the earlier lookup misses.

This combines familiar memoization, reverse dependency lists from
incremental computation, FIFO second chances and bounded history of rejected
requests. A row link differs from an ordinary history tag in that it can
retrieve a result from an existing output without retaining that value
itself. No claim of novelty is intended. The checks also compare the early
LRU miss counts with Python's `functools.lru_cache`.
