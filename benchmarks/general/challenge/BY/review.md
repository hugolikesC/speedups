# Uniform catalog batches

This method transfers to jobs that already group requests by a common
catalog ID and permit shared immutable results. The main risk is **paying
for verification and then gathering every item anyway**. Matching borders
and a center stripe are poor evidence of a solid image row.

The challenger compares the first ID with a neighbor and the midpoint.
It still verifies every candidate with a full count. It keeps one immutable
output block per ID, replacing it on a width change. When the catalog is
larger than the total number of positions, it converts records on demand.
Otherwise it builds a dense table. Selection costs a pass over batch
lengths. Mixed rows use the same built-in indexed gather as the control.

| Work counted | Seed 1 | Seed 2 |
| --- | ---: | ---: |
| Detailed image positions | 8,920 | 7,920 |
| Positions in submitted failed count scans | 4,460 | 3,960 |
| Positions in challenger failed count scans | 0 | 0 |
| Banded image output slots shared by reusing blocks | 2,230 | 1,386 |

Neither packing nor notices reused a block on either seed. The extra cache
can lose there. A row differing only at its last ID also favors the
submitted guard. In a separate sparse example with 1,200 records and
203 positions, the challenger converts only the three requested IDs.
Dictionary lookups and cache upkeep remain real costs. These counts do
not establish elapsed-time gains.

Run `python3 -B check.py path/to/trial.py`. The check compares complete
ordered values and exact types, including empty and singleton batches,
hidden differences, changed catalogs and retained replies.
