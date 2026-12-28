# Review of one-generation change masks for ordered maps

**Verdict — a useful niche optimization.** Expensive independent row transforms on persistent snapshots can benefit substantially. The case for adding masks beyond a plain row scan depends on the producer and edit pattern. On fresh, cheap inputs every incremental method in this test adds work. None of these counts establishes a wall-clock speedup.

I reproduced the reported 4,137 versus 10,240 transform calls for each of the three original applications. I found no ordering, validity or saved-answer failure. The 31/16 bound on calls relative to identity changes holds for the stated constructors. For page size b, rebuilding at the first count above half gives the maximum ratio `b / (floor(b/2) + 1)`, maximized at b = 31. The ratio gives no finite bound on **transform work relative to computing only changed rows** when individual costs vary.

## Independent application and competition

For a batch of sensor channels, return each channel's index and scaled sum of its integer readings. Vary sample counts. A sample visit is one item fed to the built-in sum. Both the nested page order and the order of actual transform calls are checked. Counters observe calls without affecting their results.

The full baseline maps every row. The scan baseline shares identical pages and otherwise makes a tuple in one pass, taking a saved answer when the aligned row reference matches. It needs no parent metadata. All incremental methods keep only the last program, snapshot and result. A new program or length forces a full map. All runs here use the reviewed constructors for comparability.

| Trace including setup | Jobs | Full calls | Reviewed calls | Scan and exact calls each | Row probes reviewed / scan / exact |
|---|---:|---:|---:|---:|---:|
| One edit on each of eight pages | 17 | 4,352 | 384 | 384 | 0 / 4,096 / 0 |
| Sixteen sibling versions then undo | 18 | 4,608 | 664 | 664 | 4,096 / 4,352 / 240 |
| Sixteen updates to a 31-row page | 17 | 527 | 527 | 287 | 0 / 496 / 0 |
| Seventeen equal-value fresh loads | 17 | 4,352 | 4,352 | 4,352 | 2,176 / 4,096 / 4,096 |

**Adverse family.** Keep 15 rows of K readings unchanged and replace the other 16 one-reading rows every job. The reviewed cutoff rebuilds all 31. Each update processes 16 + 15K samples versus 16 for scan or exact. With K = 256, that is 3,856 versus 16 per update. Including the cold job, the totals are 65,552 versus 4,112. The extra cost can grow arbitrarily even at the proved call bound. A separate loss occurs on fresh loads, where even the short-circuit fallback tests 17 identities per page before doing all the work.

## Improvement — recover the exact identity difference

`Mapper('exact', Work())` in `independent.py` keeps the existing page layout. A verified parent edge yields the same difference mask in either direction. For siblings require the **same non-null parent stamp**. Positions marked on just one side differ from the common original. For positions marked on both sides, compare current references. A shared replacement can be the same object, or the two edits can differ. XOR alone loses the latter changes. Two unrelated loads with null parents have no such certificate.

Scan unrelated pages to completion. Patch exactly the differing positions in increasing order, rebuilding directly only for a fully changed page. This uses exactly M transforms under the original definition of M. It adds no history. The trade-off is extra work when many cheap rows change.

On siblings, exact saves 3,856 row probes relative to the reviewed version. It makes 504 link or null tests versus 136, computes two mask combinations on each of 120 sibling pages and extracts 240 overlap bits. Both perform 408 patch extractions and replacements and copy 8,704 answer references through lists and tuples. The scan baseline transfers 3,944 old answers directly into new tuples. All three test 136 page identities and write 144 outer slots.

On the 31-row case, exact spends 256 patch operations and 992 answer reference copies to avoid 61,440 sample visits versus the reviewed rule. Scan transfers 240 old answers. For cheap transforms it may be preferable to keep the scan or full baseline. On striped edits the reviewed scheme avoids 4,096 probes versus scan, at the cost of 128 parent tests, 128 patches and 8,192 versus 3,968 copied references.

## Setup, retention and replay

| Trace | Loads | Writes | Input table slots | Row reference copies | Page stamps | Outer answer slots per method |
|---|---:|---:|---:|---:|---:|---:|
| Striped | 1 | 128 | 392 | 8,448 | 136 | 136 |
| Siblings | 1 | 384 | 392 | 8,448 | 136 | 144 |
| 31 rows | 1 | 256 | 49 | 1,023 | 17 | 17 |
| Fresh | 17 | 0 | 136 | 4,352 | 136 | 136 |

These are logical construction counts per run. Each write also compares the original reference and updates a bit. Each edit batch sweeps the page mask array. Full and scan could omit stamps, mask slots and mask maintenance in a dedicated producer. Incremental retention is linear in the last input and output plus payloads. Saved validation replies, branch roots and the flat oracle belong to the test harness.

Run `python3 -B independent.py` for the standalone comparison using synthetic page fixtures. To include the reviewed implementation and its construction counters, put its directory on `PYTHONPATH` and run `python3 -B -c 'import independent, experiment; independent.main(experiment)'`. The tests also cover empty and partial pages, restored writes, program changes, unrelated loads, shape changes and all 3,125 arrangements of five sibling identity relationships across five positions. Replies are checked again after engine release.
