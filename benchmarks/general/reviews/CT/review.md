# Can comparison certificates replace a timeline index?

**Verdict — niche reuse, with a loss for the original one-entry policy.**
The original used more value comparisons than a direct scan on every
family here. Four cached regions helped on interleaved queries. An index
built from the interval data needed fewer comparisons than either cache
on all four families, at a separate cost in construction and storage.

## New application and competing methods

An integer tick x is in [0, 2²⁴). A static stack contains 256 layers in
front-to-back order. Return the style of the first layer covering x in
its half-open lifetime, or zero. Preserve the full order of online replies,
including duplicates. No method sees future positions.

* **Scan** stops at the first match.
* **One** reproduces the one-dimensional comparison recorder and pause
  policy for this scan. Each test `x < c` narrows a half-open interval.
  Every point inside follows the same path by induction. Touching intervals
  with equal integer answers can be united. A fourth consecutive miss
  clears the cache, runs directly and bypasses the next 16 calls.
* **FIFO** retains four intervals, examines them oldest first, tries a join
  with the newest on a miss and otherwise replaces the oldest when full.
* **Hold** makes one change to FIFO. After four consecutive recordings it
  stops writing for 16 requests, still probing all entries. A missed probe
  during this pause runs the ordinary function. A hit resets the streak.
  This preserves partial coverage when the working set exceeds capacity.
  Both cache size and pause are fixed in advance.
* **Sweep** sorts starts and uses a priority heap keyed by stack position.
  At each next start or visible expiration it discards expired heap roots,
  adds all starting layers and emits a breakpoint only on a style change.
  Expirations hidden under an earlier layer cannot change the visible
  style. Binary search includes a breakpoint at the query position.
* **Bins** uses the top eight tick bits to choose one of 256 lists. Each
  layer is appended in priority order to every cell from `start >> 16`
  through `(end - 1) >> 16`. No possible winner is omitted. The ordinary
  scan on the selected list resolves partial coverage and priority.

Hold can wrap other pure scalar functions using only `x < c` against
ordinary integers, with fixed captured data and exact integer results.
No other observation of x is supported. The callback may compute c from
earlier decisions. The counters are observers only. Changing the fixed
data requires a new instance. The idea uses standard interval guards,
bounded FIFO caching and admission control. No novelty claim is intended.

## Measurements in work units

Run `python3 -B independent.py` with Python 3.10 or later. Local seeds
19, 73 and 211 generate independent stacks with uniform starts and lengths
up to 1/64 of the timeline, clipped at its end. Four or five playheads
take turns, each advancing by 24 ticks plus fresh position jitter in
[-4096, 4095] around its trend. Scatter queries uniform positions.
Covered prepends a layer covering the entire domain to the Scatter input.

Each row sums three cold runs of 480 queries. Counts include all data
comparisons for scans, recording bounds, probing guards, joining answers
and intervals, sorting, heap ordering, processing timeline events and
binary search. Loop control, policy counters, observer code and output
verification are excluded. Construction without data comparisons still
has costs, itemized below. These are operation counts without timings.

| Family | Scan | One | FIFO | Hold | Sweep | Bins | Hold hits / 1440 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Four heads | 153000 | 171240 | 9737 | 9737 | 24532 | 3164 | 1428 |
| Five heads | 208084 | 246610 | 426215 | 131570 | 24322 | 3542 | 888 |
| Scatter | 251041 | 290464 | 502929 | 308092 | 24565 | 3385 | 33 |
| Covered | 2880 | 2886 | 2886 | 2886 | 19512 | 2880 | 1437 |

**Hold ledger.** The four middle columns sum to the Hold comparison count.
Every recording creates one probe and writes one interval. Every bound
comparison updates one endpoint. At most four triples survive per cache.

| Family | Layer visits | Scan tests | Bound updates | Guard tests | Join tests | Writes | Raw misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| Four heads | 817 | 1275 | 1275 | 7176 | 11 | 12 | 0 |
| Five heads | 60722 | 83631 | 40415 | 7255 | 269 | 270 | 282 |
| Scatter | 163839 | 245921 | 53283 | 8565 | 323 | 294 | 1113 |
| Covered | 3 | 6 | 6 | 2874 | 0 | 3 | 0 |

* Sweep spends 13252 comparisons building the first three families' index
  per row across seeds. There are 768 pushes, 768 pops and 653 retained
  breakpoints. Covered costs 16632 build comparisons, 771 pushes and pops
  each, and six breakpoints. Sort and heap counts can vary by interpreter.
* Bins allocates 768 lists per row, computes two endpoint shifts per layer
  and stores 2276 references across seeds, or 3044 for Covered. Each query
  needs a shift and a list lookup before the scan. Candidate visits are
  1582, 1860, 1850 and 1440 in table order. Wide layers can require up to
  256 references apiece. Construction and storage scale with postings.
* The executable prints the first 16 calls per seed including setup.
  On four heads, the three prefixes cost Scan 5100 comparisons, Hold 2777,
  Sweep 13628 and Bins 110 plus its full list construction. Across all
  1440 calls, Bins saves 6573 comparisons over Hold. In a cost model with
  equal comparison prices, Bins wins if its additional noncomparison costs
  over Hold are below that margin. Python operator dispatch and list writes
  have different costs, so this cannot establish a runtime ranking.

## What failed

Four heads had 1431 distinct positions summed within seeds. Twelve
recordings sufficed, with zero successful joins. The gain came from
remembering disjoint paths. With five heads, four FIFO entries missed
on every request. Holding them recovered 888 hits but still cost over
five times Sweep's comparisons. Scatter lost to Scan even with the pause.
Covered shows why hit rate alone misleads. Two guard tests merely replace
two cheap tests of the first layer.

Use this wrapper only where a few stable regions recur, a miss is
expensive and building a domain index is unattractive. For a known
bounded timeline with short layers, test the posting lists first.
There is no evidence here for a major general speedup.

The checks compare every ordered answer with an independent first-match
expression and recheck saved replies after the engines are released.
They also cover empty stacks, boundaries, ties, duplicate requests and
all 1728 ordered triples of nonempty intervals on endpoints 0 through 3
with two possible styles per layer.
