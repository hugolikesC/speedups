# Sharing two stages of a first request

A single small batch runs directly. Larger jobs can share work independently at the input, intermediate and ranking stages. Every table starts empty and belongs to one call.

## Deciding what to share

The input check looks for repeats in up to 32 leading items. A quarter of that sample repeating is sufficient. On a longer batch, fewer repeats can qualify when the sample suggests enough duplicate pairs over the full length. A count of the first item also catches some longer cycles. If the endpoints recur in a previous unindexed batch, its completed values can supply the first table without rerunning either callback.

For a promising batch, an exact dictionary lookup can supply all final values. On a miss, the code computes only distinct missing inputs and gathers the results in position order. A change to any field clears this table and disables replay of the old answer. An empty batch still commits changes. Equal replacements leave the calculation unchanged.

Plain scoring uses a lazy map. Watched scoring passes the current dictionary lookup to each call. The first few actual scores double as a sample for the second stage. Each sampled score goes back into the stream once. For example, distinct orders may resolve to just a few delivery distances. A lazy dictionary can then evaluate the cost function once per distinct distance while resident. This table survives field changes because the second function depends solely on its integer argument.

## Stable ranking

Identical inputs within a frame guarantee equal results. Their first k positions win without scoring. For a single winner the first occurrence of the maximum wins. When many final values repeat, the code checks whether the maximum alone fills a short list. If so, successive searches resume just after each winner, scanning disjoint intervals. Otherwise a heap or stable descending sort selects positions in original tie order. Sample decisions only select strategies. No sample establishes that two answers agree.

## Costs and limits

For n positions, mapping uses expected linear work under ordinary hashing plus callback and field update costs. Integer costs depend on bit length. Endpoint probes can also scan the last evaluated frame. Ranking adds linear work on the tie shortcuts, O(n log k) for a heap with k above one or O(n log n) for sorting. Besides fields and replies, storage includes temporary frame data, the last evaluated batch, at most 4096 intermediate entries and at most 8192 input entries. Larger indexed batches are processed in blocks.

A repetitive prefix followed by unique values can waste table work. A rare maximum can make the tie check an extra pass. Frequent field updates discard even unaffected source results. Hash collisions, table resets and cheap callbacks can all favor direct evaluation.
