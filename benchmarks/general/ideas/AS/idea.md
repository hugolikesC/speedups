# Validating ranges of cached answers from recent writes

When many rows use a shared setting with a few recurring values, keep a
separate cache for each value. Within each cache, group consecutive outputs
and test recent **writes** against masks of past readers. A change costs one
journal entry even when a million rows read that input. A short query only
visits the groups it intersects. Later queries can reuse any overlap.

## Contract

`Tiles(cells, fn).apply(mode, edits, lo, hi)` commits the ordered
`(cell_index, value)` pairs in the `edits` tuple, then returns a tuple of
`fn(i, mode, read)` in increasing order for `lo <= i < hi`. Repeated
edits use the last value. An empty range still commits. Cells are a fixed
vector of plain integers. Use valid nonnegative indices, a fixed finite row
domain and a small declared domain of integer modes. A mode might select
a price list, a waveform statistic or a workflow policy. The caller already
knows this setting. There is no search for a good cache key.

Callbacks must be deterministic, total, pure, synchronous and nonreentrant.
Every mutable input, including a selector or an absence flag, must come
through `read` during the call or through `mode`. Do not keep the reader or
mutate engine state. Results must be deeply immutable and compared by value.
Rows must be independent of request boundaries, order of invocation and past
calls. A running total with a hidden accumulator violates the contract.

## What gets skipped

1. Log each actual cell change in a single 32-entry circular journal with a
   growing sequence number. Switching modes simply selects another bank.
2. Index each aligned 16-row tile by mode and start. Allocate only on demand.
   Keep a dirty mask (initially all ones), the last journal position and 16
   answer slots. During evaluation, OR the row bit into a mask for each cell
   read. Keep at most 64 distinct keys per tile. Beyond that cap, put any
   row reading an unindexed key into a spill mask. All masks accumulate.
   Even replacing an answer requires no scan of its former dependencies.
3. On a tile visit, OR the masks of all intervening written keys into dirty.
   Include the spill mask on any change. If over 32 changes have intervened,
   mark everything dirty. Update the position only after marking even the
   rows outside the requested interval.
4. Evaluate only requested dirty bits, recording reads before clearing each
   bit. Copy the requested slices in order. If two consecutive visits each
   find every requested position hit by new invalidations, evaluate that
   slice directly without recording reads and leave those positions dirty.
   This guard uses information already available at the decision.

**Why reuse is exact.** A clean row has a recorded answer for this mode.
For each cell read to produce it, its bit is present in that cell's mask
or the spill mask. A later write to any such cell therefore dirties the row
before use, including across short requests and journal overruns. With those
values unchanged, induction over the callback's reads gives the same control
flow, read indices and result. A changed but subsequently restored value, or
a dependency from a previous branch, may cause extra work. Neither can
produce a false cache hit. The guard returns fresh answers and never certifies
an untracked computation.

## Cost and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
with Python 3.10+. Direct recomputes every row. Pull uses the same mode key
but stores each row's exact last read set and a timestamp. It skips validation
when no input changed and otherwise stops at the first changed dependency.
Each implementation compares edits with current values. Pull allocates one
timestamp per cell and updates it on changes. Tiles appends one ID per
change. The demonstration compares every complete reply against Direct.
Counts below include cold fills.

Each example alternates two modes over 64 requests, 63 switches and 64 real
cell edits. Eight overlapping intervals range from 1 to 128 rows. Each
implementation returns 3,984 ordered items per example.

| Application | Direct calls / reads | Pull calls / reads | Tiles calls / reads | Pull dependency probes | Tile journal probes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Catalog availability and pricing | 3,984 / 9,972 | 339 / 855 | 339 / 855 | 9,276 | 992 |
| Nine-sample waveform mean or envelope | 3,984 / 35,856 | 1,331 / 11,979 | 1,331 / 11,979 | 29,172 | 992 |
| Job readiness with short-circuit prerequisites | 3,984 / 10,885 | 1,037 / 3,043 | 1,321 / 3,658 | 9,343 | 992 |

Pull visits 3,984 row records each time. Tiles visits 288 groups, allocates
16 and advances 272 existing cursors. Each journal probe reads one ring
entry and looks up one mask. A Pull probe checks one dependency timestamp.
These are different operations. In the waveform control, processing the mode
as an ordinary tracked cell in one bank causes 127 actual changes, 3,984
callbacks and 39,840 reads including the extra mode read per call.

| Application | Pull keys installed / retired | Tile tracked reads / new bits | Tile retained key masks | Tile slices in items / direct bypass |
| --- | ---: | ---: | ---: | ---: |
| Catalog | 855 / 235 | 855 / 672 | 672 | 3,984 / 0 |
| Waveform | 11,979 / 9,675 | 11,979 / 2,304 | 384 | 3,984 / 0 |
| Workflow | 3,043 / 2,428 | 3,483 / 1,044 | 523 | 3,916 / 68 |

Each tracked read attempts one dependency insertion or mask lookup.
`installs` counts saved results, `advances` counts successful Pull
revalidations or existing tile cursor moves. The printed `retained` tuple
counts answer slots, stored dependencies or mask bits, keyed masks and
timestamp or journal slots. Spill bits are counted separately. These are
logical units, not bytes. All methods copy the initial input vector and
materialize every output. Tiles also slices answer lists before extending
the output list. Pull and Tiles both convert their lists to tuples.

For E edits, R results, V intersected tiles, A new tiles, P journal probes
and H tracked reads, the expected extra bookkeeping for Tiles is
O(E + V + 16A + P + H) with ordinary dictionary costs. P is at most 32V.
Add callback work on misses and bypasses and O(R) output work. Auxiliary
storage beyond the input and replies is 32 journal entries plus up to 16
saved values and 64 keyed masks per visited (mode, tile), plus per-tile
metadata. Sequence numbers need logarithmic bits in the change count.

Break-even requires the cost of skipped calls to exceed journaling, tile
lookups, allocation, mask tests, tracking and extra copying. For the waveform
that budget is the cost of 2,653 omitted calls, against 64 log writes, 288
visits, 16 allocations, 992 probes, 11,979 tracking attempts, 2,304 bit
insertions, 1,331 installs and 3,984 sliced items. Against Pull there are
zero saved waveform calls. The trade is in validation and maintenance.
These counts alone cannot establish elapsed speed.

## Where it loses

- One genuinely changing shared cell affects all 128 rows for 16 calls.
  All methods evaluate 2,048 rows. The guard cuts tracking and installs
  from 2,048 to 256 but still pays cache overhead.
- With 33 unrelated writes before each of 16 full requests, Tiles overruns
  120 times and runs 2,048 callbacks. Pull runs 128. Lengthening the journal
  also increases the maximum probe cost.
- With 80 independent inputs in one tile, four rows spill. Unrelated writes
  yield 76 calls for 256 items versus Pull's 16. Old branch masks can also
  persist indefinitely, as the workflow trace illustrates.
- Eight one-off singletons in separate tiles reserve 128 slots, saving no
  calls. Prefer Direct for known one-pass scans or unbounded mode domains.
  Callbacks with large retained results also need an explicit memory budget.

The method draws on memoization by arguments, dynamic read tracking from
self-adjusting computation, write logs for optimistic validation, dirty
regions and inverted bitmap indexes. The combination tested here moves
fan-out work to requested tiles and bounds their reader metadata while
allowing conservative extra evaluations. No novelty claim is made.
