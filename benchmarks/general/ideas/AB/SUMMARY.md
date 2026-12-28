# Indexing repeated group queries with bounded posting lists

A drawing editor may repaint just three layers out of thousands. Objects change color or move within a layer. The renderer needs their current values in drawing order. By saving row numbers for frequently used layers, it can skip searching the entire drawing on each repaint.

## Learn the shape of a group

In `experiment.py`, the first request for an uncached integer label scans the entire column of layer labels. The scan records the first and last matching positions and the number of matches. These three integers can be enough to answer a repeat. An empty group needs no visits. If the count equals the length of the inclusive interval, every row in that interval matches. Two matches separated by a gap are exactly the two endpoints.

Suppose five objects on a layer occupy rows 0, 601, 1,800, 2,900, and 4,095. The first scan establishes that three matches lie among the 4,094 interior positions. The second request checks the interior and records the three positions while rendering the layer. Later requests visit the first object, the three recorded objects in order and the last object. Each visit reads fresh values.

A queue holds eight recent records in arrival order. A repeat before eviction promotes a record to one of four active slots. When these fill, promotion evicts the least recently used active record. Single requests for unrelated labels cannot evict active records.

Only promotion can start a posting list. For a group with gaps, let K be the number of interior matches and W the number of interior positions. Store the list when K is positive, K is at most 16 and W is at least three times K plus eight. Otherwise keep the bounds. The rule assumes one more use. It budgets one write, one read and one eventual release per position plus eight units of setup. These weights are a heuristic. No future request is guaranteed.

## What the scans cost

The five-object example comes from a checked demonstration with 32 requests over 4,096 rows. A direct scan made 131,072 label comparisons. Keeping just the bounds took 131,010. Recording the interior positions took 8,190, including the first two requests. The list received three writes and 90 reads. All three methods returned the same 160 results in order, with IDs and values changing between calls.

A second trace mixed three repeated labels with 24 single requests. Across 96 queries, direct selection made 393,216 comparisons and the indexed version made 114,686. The latter also required 96 active table lookups, 30 recent table lookups, 66 recency updates and 16 evictions. Label counts exclude dictionary operations and output construction.

## Where reuse ends

Requests run sequentially. Each visit must finish without calling the selector again. The same immutable tuple of labels must stay aligned with the rows. Replacing it clears both tables, even for an equal copy. The cache holds the tuple until replacement or explicit clearing. Its limit of 12 records and 64 interior positions excludes that input, container overhead and the output.

In a trace of 16 labels requested twice each, all 16 lists went unused. Alternating labels can exceed the posting limit and still require almost every comparison. If many groups recur, a full inverted index may be worth its construction and maintenance costs.

## Groups that change

The programs in `trial.py` use explicit assignments at fixed row positions. They cache complete sorted lists for up to eight requested groups of at most 32 members each. A move updates any cached source and destination. Insertion or removal can shift entries. A group that outgrows the limit leaves the cache.

One program delivers events as subscriptions change. Another quotes stock picks in arrival order as lots move between bins. A third finds the nearest vehicle in a dispatch zone, breaking ties by row order. The adverse case sends every event to a different topic, testing the cost of searches with no reuse.
