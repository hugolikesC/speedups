# Bounded reuse across scans and changing scores

`make(score, post, initial, k, capacity)` creates a processor. Each `apply(items, changes)` applies all replacements, then returns projected values in input order or the top k position indices. A missing initial dictionary selects plain scoring. An empty dictionary still selects watched scoring.

## Admission under pressure

Separate CLOCK queues govern source keys and raw inputs to the postprocessor. The source table stores only final values. The post table sees one request per source that actually needs scoring, so distinct sources can give a shared intermediate value credit even when the sources themselves churn.

Each batch counts requests before choosing victims. Hits earn two credits up to three. Repeated misses get first choice of space and start with one credit. Singletons start with zero. A probe removes an uncredited resident or spends one credit and rotates that resident to the back. The entire batch gets at most three probes per excess miss and at most one turn around the original queue. Consequently a current hit survives regardless of where it first occurs in the batch. One long scan cannot drain multiple credits from any resident. Excess requests share a temporary table and leave no history. Exact frame repeats defer a single boost to maximum until the frame changes.

## Exact refresh and ranking

Watched entries record distinct fields read and reverse links from fields to keys. A real edit marks all linked entries stale, even when the current batch is empty. Unchanged prior reads imply the same next read and result by determinism. A requested stale entry runs again and replaces its links even if its output stays equal. Eviction removes the links. Bypassed keys use direct field reads.

Only a fully resident frame within capacity can retain its order and reply. Repeating that order requires rescoring just its stale keys. Each unseen raw value still needs an exact post call. A hidden threshold cannot safely be inferred from past examples. Equal final values preserve the reply even when raw scores and dependencies change.

For ranking, a changed key is harmless if both its old and new values fall below the previous last winner. Equality at that boundary is also harmless when all its positions follow that winner. A lazily built set of keys through the boundary checks this with duplicates. If any edit fails the test, the processor ranks afresh. Stable descending sort preserves increasing positions within ties. A small prefix consisting solely of maxima can instead be collected in positional order.

## Costs and limits

With ordinary dictionary costs, a new order takes linear work in frame length plus edits, reverse links visited, dependency maintenance and callback costs. Leaving a repeated frame also touches its distinct keys once for the deferred boost. Sorting adds up to O(n log n) for n positions. A repeat can still require linear tuple comparison, building a boundary set or rebuilding the reply.

With F fields and capacity C, persistent storage uses O(F + C) entries plus dependency sets with at most C times F links in each direction. Frame scratch is O(n) plus temporary read sets and a possible boost table of at most C keys. Zero capacity keeps only field state between calls.

Counters and dependency bookkeeping can dominate cheap callbacks. Short scans may miss good eviction candidates, old credits delay adaptation, and broad edits can force every score to run. The one-turn probe budget transfers independently to other batched caches. The cutoff test transfers to any stable position ranking with unchanged input order.

`check.py` compares complete saved replies with direct evaluation. It exercises branch changes, hidden thresholds, scan resistance, eviction, empty frames, large integers, reordered duplicates and both output modes.
