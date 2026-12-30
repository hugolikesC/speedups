## How many trail queues would cancel one studio win?

Two simulated requests each return all 4,096 rows. Both need the second key for every row. On CPython 3.15.3, the same choice saves over a millisecond on one request and nearly triples the time on the other.

**Columns** reads declared fields directly. It had the lowest total time among six fixed methods across 99 applications. **Automatic** checks the row count and requested length. For both full lists it chooses [[Manual · Select a stable prefix by column number|Getters]], which groups rows by the first key and sorts ties by the second. Both methods preserve input order when both keys match.

| Request | Columns (µs) | Automatic (µs) |
| :-- | --: | --: |
| [[Team BM]] · Stencils | 1,382.854 | 377.375 |
| [[Team BP]] · Audio stops | 74.166 | 221.688 |

Each estimate is the median of 14 calls in microseconds (µs), with rows already in memory. Both times include internal setup, ranking and building the output tuple. Automatic also pays for choosing the method. Startup, preparing inputs and checking answers are outside the clock.

The **print studio** sorts stencils by drawer code, then by calculated sheet area, largest first. Automatic saves **1,005.479 µs**.

The **walking trail** orders recordings by two integer fields, section and distance. Automatic costs **147.522 µs** extra.

The team notes divide Columns time by Automatic time. That gives 3.6644× for the studio and 0.3346× for the trail. A ratio below one favors Columns.

## Change the mix

Multiply the trail penalty by seven. Using the displayed medians, seven queues cost an extra 1,032.654 µs, just 27.175 µs more than one studio run saves. This estimate assumes each call costs its median.

In [[How 16 wins paid for 83 losses|the 99-case comparison]], each application contributes one median per method. All 83 losses together cost about 745 µs, less than the studio alone saved. With the other 15 wins included, total time fell from 20,656.35 to 14,947.06 µs.
