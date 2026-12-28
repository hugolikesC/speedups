# Reordering dependency checks under mixed batch sizes

**This is a niche result.** First-hit profiling helps when many checks
succeed together and enough large requests follow training. A competing
algorithm that collects every match on a smaller sample wins on ordinary
dense and mixed batches. The choice of which side to scan can matter more
than the check order.

## Application and improvement

A build target has 96 distinct file dependencies. For each batch of changed
files, return one Boolean indicating whether to rebuild, in arrival order.
The inputs are a dependency tuple and existing, stable dictionary key views
of changes. Keys must have pure, stable equality and hashing. The caller
does not need the identity of the first overlapping file.

The improvement is to **profile only where the learned order can matter**.
Store the dependencies in insertion order as a dictionary key view.
On this interpreter, calling `plan.isdisjoint(batch)` between two such views
iterates the shorter side. Small batches can therefore test their own keys
against the index. Only large batches train the dependency order. After
training, one built-in call handles both cases without a Python size test.
Changing the iteration side or the order preserves the existence of an
overlap. Iteration strategy and the work counts are implementation dependent.

Run `python3 -B independent.py` with Python 3.10+. The six methods are

- **Tuple** scans the dependency tuple against the batch.
- **Reverse** builds a frozenset of dependencies and probes it with change keys.
- **Native** uses two dictionary key views in their original order.
- **Tuple-fit** reproduces the first-hit method with blocks of eight and
  zero cost allowances. Rank by first wins on 32 batches. Keep the order
  only if the next 32 give a positive lower bound on visits saved. For
  each original winning block its old offset minus its new offset is a
  lower bound, since its original internal hit still exists.
- **Marginal** builds the native index and takes full intersections on
  the first 32 large batches. It counts every match with `Counter.update`
  and rebuilds the index by per-file frequency. This competitor has no
  validation pass and needs no extra disjointness calls.
- **Dual** combines first-hit profiling on large batches with the ordered
  index. Its sample answers come directly from the profiling calls.

## Falsification tests

Each row below sums two fresh seeds, 619 and 2281, with 512 batches each.
Every method sees the same 1,024 batches. Columns after Shared count actual
key hash callbacks, including algorithm-specific setup and replacement.
Shared gives additional input-map inserts and corresponding hash callbacks
common to all methods. Keys have distinct objects for equal IDs and unique
hashes for different IDs. Counts describe these keys on the tested runtime.
They do not measure elapsed time or internal hash-table operations.

| Family | Shared | Tuple | Reverse | Native | Tuple-fit | Marginal | Dual |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dense | 114,920 | 71,400 | 64,087 | 71,592 | 27,624 | 20,398 | 28,008 |
| Mixed | 30,608 | 77,256 | 17,188 | 19,512 | 69,128 | 11,865 | 13,848 |
| Small | 2,433 | 79,730 | 2,433 | 2,433 | 79,730 | 2,433 | 2,433 |
| Rare | 5,951 | 79,109 | 4,112 | 4,459 | 79,109 | 5,535 | 4,459 |
| Drift | 30,711 | 67,993 | 15,746 | 10,801 | 64,393 | 10,537 | 14,065 |
| Front | 114,788 | 78,848 | 1,216 | 79,040 | 14,336 | 7,808 | 14,720 |
| Bundle | 114,920 | 69,184 | 58,063 | 69,376 | 25,408 | 29,154 | 25,792 |
| Mixed bundle | 58,341 | 74,654 | 30,713 | 36,051 | 54,846 | 19,782 | 17,843 |

Small batches contain 0–5 files. Large batches contain 97–128. Mixed has
one large batch in four, rare one in 32. Dense is all large. Bundle replaces
a common pair with 24 co-changing files, so marginal ranking promotes many
redundant checks. Mixed bundle alternates those large batches with small ones.

**The closest win is fragile.** On mixed bundle, Dual used 1,939 fewer
hash and 834 fewer equality callbacks than Marginal, but made 1,003 extra
batch operations when counting each disjointness or intersection call once.
The hash savings alone cover 1,939/1,003 ≈ 1.93 hashes per extra call
if all other costs cancel. The full
comparison must also account for these differences across both seeds.

| Work on mixed bundle | Marginal | Dual |
|---|---:|---:|
| Equality callbacks | 1,379 | 545 |
| Index entries written including rebuilds | 384 | 384 |
| Explicit rule references copied | 192 | 192 |
| Python size comparisons | 126 | 254 |
| Profiled batches | 64 | 128 |
| Matches counted or winning blocks credited | 894 | 118 |
| Sort keys | 192 | 24 |
| Disjointness calls | 960 | 2,027 |
| Full intersections | 64 | 0 |

Each method uses O(m) auxiliary space for m dependencies, excluding
outputs and input maps. The learned indexes have at most one replacement
per stream. Marginal also builds temporary intersection sets and a frequency
map. Dual uses 12 blocks and 12 counters here. There is no ongoing cache
maintenance. Hash and equality counts already include index and counter work.

**Failure cases.** Front puts the only matching file first in every large
change map. Reverse uses one lookup per batch plus setup. Dual still learns
the wrong traversal direction. Drift moves the dense hit to the first
dependency just after validation, costing Dual 3,264 more hashes than Native.
Rare never fills the first training sample and wastes 240 extra calls.
On all-small streams Dual ties Native on hashes while adding 1,024 size
comparisons. Use a direct indexed check when large batches are scarce or
a matching change usually appears first. No universal speedup follows.

All 96 ordered lists matched an independent integer-ID test, totaling
49,152 Booleans. The checks revisit retained lists after subsequent runs
and release of local plans. Additional cases cover empty and equal-sized
views, both argument directions and repeated inputs.
