# Sharing results across regions of a dataflow graph

A warehouse plans eight weeks of shipments in full cartons of 12 units. Shelves holding 25 and 35 units each supply two cartons. If they follow the same schedule and penalty rules, one calculation gives both shelves their remaining cartons and shortfall costs. Adding a unit to the second shelf changes its input to three cartons. The cache may already hold that answer for another shelf.

Look for a point where one value determines many results. An intensity level can determine a pixel’s color and brightness. A card’s width in text columns can determine both its height and whether it overflows. Reuse depends on the exact calculation that follows.

## How reuse works

The program walks a fixed acyclic graph in dependency order. A step that reads a raw source starts a region. Later steps join an existing region when all their inputs come from it and the region has fewer than 64 steps. Otherwise they start a new one. Each region has one entry step, which can read several inputs.

Regions share a cache key if their entry values match and they have identical internal operation IDs, ordered connections and required outputs. Each instance saves its own intermediate values on its first miss. A hit supplies all outputs together and leaves that private snapshot untouched. A later miss updates the snapshot from the last input processed locally. Only changed outputs trigger downstream work.

Operations must be pure, defined for every allowed input and independent of call order and object identity. Values are plain signed 64-bit integers. The caller supplies all initial values and then batches of edits with each source listed at most once. Each batch is atomic. Results retain their requested order and duplicates. Finding edits in full snapshots would require another scan.

## What is guaranteed

Ordinary change propagation calls each step initially and whenever its immediate arguments change. Consider only the requests when a region updates its private snapshot. Each call there matches the most recent ordinary call to that step with exactly those arguments. The next call to that step requires changed arguments, so it must match a later ordinary call. From initialization through any update, each step’s argument sequence is a subsequence of the ordinary one, even with eviction. One update can still do extra work when a miss follows several hits.

## What the counts show

In `experiment.py`, the synthetic stock graph had 1,583 steps. Setup grouped them into 95 regions and recorded 142 external dependencies. Initialization and 96 batches containing 136 edits returned 9,409 output fields. Ordinary change propagation made 4,237 calls. Caching individual steps took 2,403 calls and caching regions took 1,413. The initial request favored individual steps with 434 calls against 839 for regions.

The comparison allowed 192 cache fields for regions and 336 for individual steps to equalize the upper bound on stored values. Each key and result component costs a field, plus two links per record for least recently used replacement. Python storage overhead is excluded. The region cache had 128 hits in 152 lookups and inserted 24 records. Hits still require key comparisons, recency updates and output assembly.

With 41 distinct inputs reduced to parity after the entry step, the region method made 574 calls against 95 for individual caching with equal 96-field budgets. Disabling lookups after repeated misses can also hide later reuse.

## A separate batch method

`trial.py` explores a different way to share work across outputs. It packs integer coefficients into fields wide enough to prevent overlap and uses one multiplication to collect dot products at many offsets. The tests compare costs across kiln start times, count pairs of journey legs by total duration and score grayscale patch placements by squared error. The adverse case permits few starts across a week, so packing the full series may waste work.
