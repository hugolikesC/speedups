# Reuse two stages within one job

The first batch builds the lookup tables while calculating its own answer. It needs no earlier request or sample run. A dictionary preserves the order of distinct items, so each distinct item gets one score. A second dictionary does the same for the raw scores passed to the postprocessing function. The program expands repeated values back into their original positions. When a stage has no duplicates its result is already in order.

For example, take four copies of the sequence 0, 1, 2, 3 followed by a second frame in reverse order. Divide each item by two with integer floor division, then square the result. The first frame needs four scores and two squares. The second needs neither. The top three positions are (2, 3, 6) and (0, 1, 4), respectively. A fresh two-stage loop calls each function 32 times over these frames.

## How reuse stays exact

Later frames gather final values from the item dictionary with `itemgetter`. The dictionary computes missing entries on demand. Postprocessing depends only on its integer argument, so that table remains valid across field changes.

Each watched score subscribes its item to every field it reads. A genuine replacement removes the field's subscribers from the item dictionary before any scores run. If a cached calculation survives, its first read still returns the same value. Determinism preserves each following branch and read in turn. Recomputing installs the new subscriptions. Old subscriptions on other fields can cause unnecessary eviction, which avoids searching for them after each edit.

An equal consecutive request can replay its reply if fields stayed unchanged. Equal final value tuples also give equal rankings. For a small selection, a previous score near rank twice k can filter candidates. If at least k positions qualify, every discarded position scores strictly less. Otherwise the program sorts the full set. Stable descending order keeps earlier ties first.

## Costs and limits

The cache counts new item entries, including replacements. After a frame takes that count above 4,096, both tables and all subscriptions expire together. Frames longer than 4,096 and small final batches without an existing cache use direct evaluation. If a cached batch of at least 64 positions needed new post results for at least seven eighths of its positions, the next large batch can also run directly. Its first 16 items must be distinct and absent from both the cache and the previous skipped sample. This can miss reuse concentrated later in a batch.

With ordinary dictionary hashing, the scan takes linear work plus callback costs. Removing subscriptions costs at most the number previously recorded over the job. Ranking can require a full O(n log n) sort for n positions. Each table holds at most 8,192 entries before a reset. Field subscriptions, the current batch, a prior score tuple and the required answers use additional space. Distinct cheap inputs, frequent field changes or many tied scores can leave little work to save.
