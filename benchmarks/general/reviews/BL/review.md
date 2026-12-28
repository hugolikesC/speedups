# Overlapping expansion works best for shared views

**Verdict — useful niche optimization.** I found no violation of the
packed method's byte bound or ordered-output contract. On a varied source,
packing wrote 64,848 bytes for 1,022,256 bytes of requested views. On the
same windows with flat delivery it wrote 1,087,104 bytes, exceeding the
1,022,256 bytes of exact memoization. Repeated content at different
coordinates also defeats the idea that the union is the minimum work.
The counts give no general runtime guarantee.

## Independent test

A warehouse batch contains kit IDs. Each expands into an ordered list
of four-byte aisle, shelf, bin and quantity records. A workstation asks
for the pick sequence for a contiguous run of kits. Digital kits can have
empty lists. This preserves the common, immutable, context-free byte
dictionary required by `fanout`. Reordering picks, coalescing quantities
or applying substitutions based on inventory would change the problem.

I compared the original `memo`, forced `packed` and `auto` functions with
three methods in `independent.py`. All use the same ordered inputs and
return fresh read-only contiguous views or immutable bytes.

- **Content** memoizes the actual source substring after exact interval
  deduplication. Equal byte strings necessarily have equal expansions.
  This pays for input slices, dictionary operations and key comparisons.
- **Local** sorts distinct multi-symbol intervals and packs each connected
  group of strictly overlapping intervals separately. It skips gaps and
  uses direct assembly for isolated intervals. Empty fragments need no
  join term. One surviving term can be borrowed. Flat projections cache
  equal pairs of byte offsets within a group.
- **Fold** adds a verified short period per group. For width W ≥ 128 and
  longest request H ≤ W/2, try periods 1 through 32 on the first 64 source
  bytes and check the first candidate against the entire remaining group.
  On any verification failure, use local packing. For verified period p,
  pack just H + p − 1 positions. Replace each group-relative start s by
  s modulo p and keep its length. Subtracting p repeatedly preserves every
  requested symbol, including when the last repetition is incomplete.
  The remapped end is at most H + p − 1 and lies inside the group. Prefix
  byte offsets then recover the exact fragment sequence. Sorting affects
  assembly only. Project all replies in original order.

## Results

Each row gives the sum of payload bytes written by multi-term joins for
view delivery. The column headed Delivered counts logical reply bytes.
The first three rows use the same 1,009 length-16 windows in a nonmonotone
order on 1,024 kit IDs. The first repeats four IDs. The second changes
only the final ID. The third uses varied IDs.

| Batch | Requests | Delivered | Auto | Forced packed | Content | Local | Fold |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kits | 1,009 | 1,033,216 | 65,536 | 65,536 | 4,096 | 65,536 | 1,192 |
| Late change | 1,009 | 1,033,168 | 65,488 | 65,488 | 5,072 | 65,488 | 65,488 |
| Varied | 1,009 | 1,022,256 | 64,848 | 64,848 | 1,022,256 | 64,848 | 64,848 |
| Islands | 256 | 517,312 | 517,312 | 32,112 | 517,312 | 32,112 | 32,112 |
| Bridge | 257 | 977,752 | 977,752 | 460,440 | 977,752 | 460,440 | 460,440 |
| Disjoint | 512 | 521,808 | 521,808 | 521,808 | 521,808 | 521,808 | 521,808 |
| One nonempty term | 128 | 11,264 | 88 | 88 | 0 | 0 | 0 |

**Cost of discovery.** On kits, auto plans 1,009 keys, maps 1,024
positions and writes 2,050 index cells. Fold uses 2,017 interval comparisons,
1,009 grouping visits, 1,023 source-byte comparisons, 19 mappings and 20
offset writes. Both read 2,018 offset cells and create 1,010 views including
the parent. Fold uses 3,027 dictionary operations versus 1,009 for auto.
Content maps 64 positions, copies 16,144 input key bytes and performs
4,040 dictionary operations. Changing one final byte wastes the entire
period check while content needs just five distinct joins.

For **flat kits**, auto writes 1,098,752 bytes including slices. Fold writes
5,288 including four cached slices, plus 4,040 dictionary operations.
Content writes 4,096 output bytes plus its source keys. On flat islands
local and fold write 549,424 bytes versus 517,312 for auto.

**Sparse demand.** Eight groups each have 32 sliding windows of length
32. Distinct lengths total 8,192 against auto's threshold of 16,510.
Forced packing sweeps 7,231 positions, maps 504 and writes 14,976 cells.
Local packing maps the same 504 positions with 1,467 interval comparisons,
eight joins and 512 offset writes. Keeping the first view pins 3,992 bytes
versus 32,112 for forced packing. A single bridge spanning all groups
raises both packed backings to 460,440 bytes. Disjoint requests expose
pure overhead from sorting and grouping without any payload saving.

## Costs and replay

For R requests and D distinct intervals the local methods pay O(R + D log D)
expected planning work with ordinary dictionary costs. Peak auxiliary space
is O(D + largest group width) excluding payloads and answers. The period
screen takes at most 1,520 byte comparisons per eligible group, then at
most W − 64 more. Content can store source keys totalling the summed
length of distinct windows. No cache survives a batch. Counters exclude
allocator behavior, internal dictionary probing, sorting moves and consumer
reads. Offset writes count logical cells. Python lists and packed integer
arrays have different costs per cell. The first backing length measures
retention of one result only.

Prefer direct assembly for known disjoint demand. Folding pays when avoided
mapping and payload copies cover sorting, verification and projection. With
inexpensive fragments or frequent near-repetitions it can lose. These are
applications of familiar interval merging, exact substring memoization and
periodicity, with no novelty claim.

Run `python3 -B independent.py` for the standalone methods. To include the
reviewed implementation, make its `experiment.py` importable and run

```sh
python3 -B -c 'from experiment import fanout; from independent import verify; verify(fanout)'
```

Use Python 3.10+ with assertions enabled. The replay checks both contracts
against literal expansion for all 3,375 ordered triples on a four-byte source,
an empty batch, 12 period and mutation cases and the seven batches above.
It releases the first view of multi-result batches, checks every sibling and
retains the last reply across later calls and destruction of the result list.
