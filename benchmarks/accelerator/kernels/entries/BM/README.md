# Shared dependencies and admission across repeated scans

The processor stores final values by source key and a separate mapping
from raw scores to transformed values. Both are local to one stream.
A positional gather preserves duplicates. A missing source computes its
value once for the frame, even when it overflows the persistent cache.

## Grouped invalidation

Each resident watched key belongs to a group identified by the set of
fields read on its last evaluation. Each field lists dependent groups.
This shares reverse links across keys even when read order or multiplicity
differs. The empty signature covers keys that currently read nothing.

A deterministic calculation follows the same path when all its previous
reads return the same values. Induct on the sequence of reads. Equal
answers through any prefix force the next field or the final result to
be the same. A field outside that set cannot cause the first divergence.

Before serving a frame, update the private fields and collect the union
of groups touched by actual changes. Remove their memberships and values.
A requested invalidated key records its new signature even when the result
is unchanged. This matters when a selector switches between equal-valued
fields that later change independently. Pure postprocessing needs only
the raw score as its key.

## Why a scan can exceed capacity

The first C entries in insertion order are residents. Additional entries
stay available until the end of the frame, then leave together. They need
no dependency records because no changes can intervene. Hits require no
individual recency updates.

After accumulated spill reaches one quarter of C, mark residents absent
from that scan. Before the next nonempty request, drop marked keys still
absent. A key needed every other scan therefore survives the intervening
scan. The post cache uses the same policy on batches of raw scores, with
expiry after gathering because it needs no dependency records. Zero capacity
discards both mappings at every frame boundary.

With 64 slots, the checks use 24 rotating scans of one set or two alternating
disjoint sets. Fields stay fixed. The counts below follow from membership
before each scan. Each requested missing key needs one score calculation.

| Keys per scan | Input positions | One set | Two alternating sets |
| ---: | ---: | ---: | ---: |
| 63 | 1,512 | 63 | 808 |
| 65 | 1,560 | 88 | 856 |

For a cycle containing U distinct keys exactly once, the first cycle costs
U evaluations. Each later cycle in these tests costs max(0, U − C), since
no resident misses two consecutive scans. This accounts only for source
evaluations. A rotation among three disjoint sets can expire keys before
their next use. Small spills can also delay adaptation to a changed working
set.

## Replies and costs

A fully resident frame of at most C positions can reuse its previous reply
when the item order repeats and no group was invalidated. Equal vectors of
final scores also permit reuse of the previous ranking. Otherwise a single
winner uses the first maximum. A small top k uses stable heap selection.
Larger requests use stable descending sorting. All three operate on positions
in ascending input order, so equal values retain the required tie order.

For F fields and D total field memberships across distinct signatures,
persistent storage is O(F + C + D) entries, with D at most F times C.
In a check with 64 keys reading a common field and one of four other
fields, grouping uses eight reverse links across four signatures.

Gathering n positions takes expected linear dictionary work plus callback
costs, dependency recording and any invalidation. Invalidating a group
visits its keys and field links. A pressure sweep can scan the residents
and requests, and temporary storage can grow with the frame. Ranking adds
linear work for one winner, O(n log k) for heap selection or O(n log n)
for sorting. These bounds count ordinary dictionary and integer operations.
Large integers and collisions can cost more.

The admission policy transfers independently of the callback interface.
Deferring eviction until a complete scan finishes prevents a miss early in
a frame from displacing a key needed later in that same frame. The extra
metadata and temporary storage can be a poor trade for cheap functions,
mostly unique signatures or frequent broad changes.

Run `python3 -B check.py` for direct comparisons, branch changes, stable
ties, capacity checks, saved replies and the scan examples.
