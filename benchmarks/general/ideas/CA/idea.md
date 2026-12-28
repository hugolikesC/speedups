# Protect intermediate values until a batch commits

An ordinary LRU can discard the value for the next row on every access.
For example, display 33 tiles in the same order on every refresh but change
the clipping threshold. A 32-entry LRU recalculates all 33 histograms on
every refresh. Keeping the 32 old histograms usable until the new result
list is ready reduces the work to **one histogram per subsequent refresh**.

## Contract

Each call supplies an indexable batch of `(key, argument)` pairs. The
required output is the ordered list `[emit(derive(key), argument) ...]`.
Use one engine per immutable snapshot and derivation. Keys must be stable,
hashable and equal only when the intermediate values are interchangeable.
Include every relevant dependency in the key or start a new engine when
the snapshot changes. Exact dictionary equality resolves hash collisions.

Both functions are pure, total and independent of call order and identity.
Values are immutable. Calls are sequential, with no reentry or mutation of
the input. The batch is available at call time. The method needs no later
batch. It changes evaluation order, so streaming delivery, callback side
effects, exception order and identity-sensitive answers are outside scope.

## Algorithm

`Deferred(K, B, max_rows=T)` carries the same K-entry recency list as
streaming LRU. It processes a batch in windows.

1. A resident entry holds either a payload or a private placeholder.
   On eviction move real payloads to a temporary victim dictionary. Restore
   a victim when its key recurs. Every row updates recency exactly as LRU
   would, including a repeated unresolved key.
2. Emit from any available payload immediately. For each unresolved key
   remember the last output slot waiting for it. Store the preceding index
   in the still-empty slot. These chains survive placeholder eviction.
3. Commit **before** accepting a new unresolved key beyond B distinct
   unresolved keys. Also commit at each multiple of T rows and at batch
   end. Starting empty, cap the first window at min(K, B) distinct keys
   so the initial payload slots can all be filled.
4. Drop the remaining victims first. Derive once per chain, fill its slots
   in reverse arrival order, and install the payload only if its key still
   has a resident placeholder. Overwriting an entry preserves recency.

A key from the start of a window is always available, either resident or
in the victim dictionary. Every other key has exactly one chain after its
first occurrence. Hence every slot gets precisely the specified value.
At commit the keys, order and payloads are exactly those of streaming LRU.
This proves the invariant by induction through arbitrary page boundaries.

**Call bound.** For each key separately, every derivation can be charged to
its first occurrence in a window where it was initially absent. That row
was necessarily a streaming LRU miss. These charges are disjoint. Thus
even with uneven derivation costs the method never does more derivations
of any key than equal-capacity LRU on the same trace. The bound covers
derivations only. The algorithm spends additional work on bookkeeping.

## A capacity boundary and its repair

For a cold batch of at most T rows with B >= K and at most K+B distinct
keys, the algorithm derives each key exactly once, in any order. The first
K distinct keys fill the cache. All of them stay available in the next
window, where at most B other keys remain. This attains the black-box
minimum when each previously unknown value must be obtained by a call.
On later batches containing the same W distinct keys, K <= W <= K+B,
there are exactly W-K derivations per batch. At most K results survived
from the preceding batch. Ordinary LRU can miss on every row.

The cutoff is sharp. Repeat a cycle of K+B+1 distinct keys in one cold
batch within T. After the first K keys, every window starts with the
preceding K cached. The next B+1 keys are disjoint from those K and each
other. The last of those keys forces a commit before it is processed.
Induction gives one derivation per row. **One more pending head** repairs
this specific cliff without adding any retained payloads. No fixed choice
covers every width. Additional row or batch boundaries can also break the
single-batch guarantee, while preserving the LRU call bound.

## Costs and replay

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
The demo builds one shared snapshot per application and compares full
outputs against direct evaluation. The checks also compare cache contents
and order against a separate recency list.

For N rows, F derivations and Q unresolved occurrences, the method performs
N projections, N input visits and final writes, plus Q extra argument
reads, Q link writes and Q link reads. Each chain is visited once.
With constant-cost keys and ordinary amortized dictionary behavior the
extra work is O(N), including clearing temporary maps. Pathological hash
collisions can make it O(N(K+B)) while leaving results exact.
Initialization uses empty maps. No precomputed index or training pass is
needed. The demo counts logical map operations, one per get, pop, set,
membership check, move, iterated entry or cleared entry. Length tests,
branches, allocation and interpreter internals are outside that count.

Up to K retained payloads are divided between the resident and victim
maps, plus at most one transient derivation result and its own workspace.
There are at most K resident entries, K victims and B chain heads. Even
boxed indices in the output are limited to T unfinished slots. Auxiliary
space is O(K+B+T) words beyond input, final output and callback storage.
A byte bound also needs size bounds on keys and payloads. Final outputs
may retain values of their own. Larger LRUs can be preferable for small
payloads. Entry counts do not imply equal byte footprints.

The following counts use K=32, B=48 and T=1024 unless marked. The direct
method derives once per row. Every method emits once per row.

| Workload | Rows | LRU32 calls | LRU64 calls | LRU80 calls | Deferred calls | LRU32 map ops | Deferred map ops | Q | Commits |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tile thresholds | 396 | 396 | 33 | 33 | 44 | 1156 | 2160 | 44 | 13 |
| Route destinations | 3840 | 3840 | 3840 | 80 | 416 | 11488 | 24801 | 2336 | 9 |
| Search excerpts | 384 | 384 | 43 | 43 | 43 | 1120 | 2125 | 43 | 12 |
| Cycle of 81 | 648 | 648 | 648 | 648 | 648 | 1912 | 7093 | 648 | 14 |
| Same cycle, B=49 | 648 | 648 | 648 | 648 | 81 | 1912 | 4347 | 424 | 2 |
| Fresh scalar keys | 384 | 384 | 384 | 384 | 384 | 1120 | 4278 | 384 | 12 |

* Tiles use 256 pixel visits and 63 cumulative additions per histogram.
  Twelve calls vary thresholds for the same 33 tiles.
* Routes use breadth-first search over 96 reachable nodes with three
  outgoing edges each. Eight calls each scan 80 origins six times for
  different destinations. The 416 searches inspect 119,808 edges versus
  1,105,920 for direct evaluation or LRU32.
* Search builds term postings by checking 256 lines per term. Twelve
  calls move a 32-term window back one item and change the excerpt range.
  They require 11,008 line checks versus 98,304 for direct evaluation.

Break-even against LRU32 on routes requires the cost of 3,424 saved
searches to exceed the net extra bookkeeping, including 13,313 more
logical map operations, 2,336 link writes, reads and input revisits each,
and window management. Against direct evaluation all bookkeeping counts.
These are operation counts, with no elapsed-time claim. Use the direct
path upfront for a known one-pass export of fresh IDs or cheap scalar
arithmetic. No sampling can guarantee that an unseen suffix will repeat.
When 80 full route tables fit comfortably, ordinary LRU80 uses fewer
derivations and map operations on this trace.

## Related techniques

The ingredients are familiar from memoization, LRU replacement, victim
caches, grouping database lookups by key, and coalescing requests for an
in-flight cache miss. Here the output slots hold the pending groups while
the recency list progresses independently of materialization. The aim is
a checkable call bound under a payload limit. No novelty claim is made.

For another comparison, grouping all positions of each distinct key in
one batch and discarding all payloads after that batch would require
exactly 80 derivations per route batch, or 640 in total. This follows from
the distinct counts, independently of the experiment. It could group that
trace using 80 chain heads and one transient payload. The 416 observed
searches save 224 against this per-batch bound. On the 81-key cycle a
grouping table with 81 heads and no cross-batch cache could also attain
81 calls. For workloads with only within-batch reuse, grouping alone is
a simpler option.
