# Transfer test for reuse before slicing

**Verdict — niche.** The original saved 156 of 192 image scans on a
repeating atlas. Ordinary full-key caches did just as well there. A learned
split rescued a difficult collision family but can still miss on a working
set of 24 tiles that fits comfortably in an exact 62-entry LRU.

## Experiment

Run `python3 -B independent.py` with Python 3.10+. The embedded original
uses two sampled words, rotating offsets after a false match, a 31-entry
trial FIFO and 31-entry protected LRU, and a pause after 16 misses.
All methods start cold per case. The caller supplies existing spans and
a total function from exact bytes to shareable immutable results. Inputs
are immutable and calls are sequential. A batch returns an ordered list,
including duplicates. The new callback scans each 32 × 32 alpha tile to
find its tight crop box. Each callback visits exactly 1,024 pixels.

Two competing exact baselines use the same 62-entry budget.

* Slice LRU applies `functools.lru_cache` to a newly sliced argument.
* View LRU probes an ordered dictionary with a temporary read-only
  `memoryview`. It creates an argument only on a miss and retains the
  resulting bytes key. Hits refresh by the stored key, avoiding a second
  view comparison. A segmented variant uses the original FIFO/LRU sizes
  and promotion rule, with no pause. Both discard the view after use.

## Improvement and control

Keep the original two initial words and length as the root key. At a
failed exact check, split just that leaf. Find a differing word by testing
the left half of the unequal interval with `startswith` on a view of the
stored key. Retain the right half if the left halves match and the left
half otherwise. The final interval of at most eight bytes still contains
a difference. One in-bounds eight-byte word covering it separates the
keys. Branch on that word for subsequent probes. Other leaves stay valid.

This borrows from discrimination trees and compressed tries. Every leaf
hit still needs either an identical position in the same immutable batch
or exact byte confirmation. Replace on conflict at depth eight. A single
LRU evicts by retracing the victim's words and collapsing a unary parent.
There are at most 62 retained leaves and 61 branches between operations.
The flat control sets depth to zero under the same LRU and never pauses,
isolating the effect of splitting from the policy change.

## Full callback counts per seed

Seeds 811 and 1217 change pixels, boxes and atlas choices. Both gave
the counts below. All 138 buffers per seed are fresh and use disjoint
positions. Each positive-length slice is proper. The last row simply
concatenates these traces with cold resets.

| Input | Direct | Slice or view LRU | Segmented view | Original | Flat | Split |
|---|---:|---:|---:|---:|---:|---:|
| Atlas, 12 recurring icons plus new items | 192 | 36 | 36 | 36 | 36 | 36 |
| Badges, 24 centered icons with clear margins | 192 | 24 | 24 | 192 | 192 | 24 |
| Wide, 48 distinct icons cycled four times | 192 | 48 | 192 | 192 | 48 | 48 |
| Scan, stock pairs mixed with one-offs | 270 | 240 | 220 | 220 | 240 | 240 |
| Chain, blank then 95 distinct point marks | 96 | 96 | 96 | 96 | 96 | 96 |
| Needles, first 24 chain tiles cycled eight times | 192 | 24 | 24 | 192 | 192 | 136 |
| Total | 1,134 | 468 | 592 | 928 | 804 | 580 |

The badges expose only transparent pixels to every original probe.
Splitting makes 24 calls instead of 192, matching both exact baselines.
It costs two branch creations, 14 discovery windows covering 2,032 bytes,
170 leaf checks covering at most 174,080 bytes and 244 or 260 extra
edge lookups. Including split construction, the two seeds sample 5,056
and 5,184 bytes respectively. Each run retains 24 tile keys at peak,
versus one for the original. On wide, the flat control alone recovers
all 144 hits. The 31 trial slots cannot hold a cycle of 48 even without
pausing. On scan, protection accounts for the original's 20-call advantage
over plain LRU, reproduced by the segmented view cache.

The point marks occupy successive unsampled words. Each follows a long
path of zeros. On chain the split cache made 724 edge traversals, 95 leaf
checks, eight splits and 87 replacements for zero hits. On needles the
depth limit left nine slots in use despite 62 available, with 1,296 edge
traversals and 127 replacements. Prefer exact keys when such patterns
occur. Bypass known one-pass inputs.

## Work beyond callbacks

All paths visit N spans and write N results. The generator, direct oracle
and checks are separate. The script prints the following cost operands
from cold starts. Key payload at peak is 1,024 bytes per live tile plus
container metadata, results and transient buffers.

* Slice LRU prepares N tiles and supplies N full keys. View methods build
  one base view per buffer and N subviews. They hash N spans plus one
  retained bytes key per miss. CPython may additionally hash each entire
  backing buffer on first use. Charge up to 1,024N + batch count bytes
  for this. Equal-key hits still require content comparison. Dictionary
  collision work is unspecified. Each view cache starts one or two ordered
  maps, with metered reads, evictions and promotions. Each miss inserts,
  each promotion deletes then inserts, and other hits refresh recency.
* Every method except direct and slice LRU slices only on callback calls.
  The original initializes two maps and 64 shifts. Each active probe
  samples 16 bytes. Each installation or promotion pops and sets a tag.
  Promotions also delete from trial. Oldest evictions add front pops.
  Other hits refresh recency and each rotation writes one shift.
* Flat and split start a root map and recency map. Each batch uses a fresh
  token as in the original. Each query or eviction traverses one root and
  one map per edge. Sample bytes equal 16N + 8 × (edges + retraced +
  2 × splits). Each miss writes a leaf and an LRU entry. A split adds a
  two-child map. Replacements delete a recency entry. Evictions pop and
  unlink the victim, rewriting a parent on collapse. Hits refresh recency
  and location. Each discovery uses a base view plus seven subviews.
  Full leaf checks cost up to 1,024 bytes apiece.

Use splits only if saved preparation, hashing and callbacks cover the
extra probes, verification, discovery, index storage and maintenance.
The optimized view LRU matched the split cache on badges and saved 112
more callbacks per seed overall. These synthetic counts establish no
elapsed-time advantage or general ranking.

The check compares every ordered output, repeats with whole bytes as
answers to catch identical crop boxes, and rechecks saved replies after
dropping the wrappers. It also covers empty inputs, duplicates, overlaps,
gate boundaries, odd final words and eviction under long collision runs.
