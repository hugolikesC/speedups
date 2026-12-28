# Bulk gathering and exact top-k repair

Construct a stream with `make(score, post, initial, k, capacity)` and submit each frame with `apply(items, changes)`. A full reply lists final values in input order. With a positive `k` the reply lists winning positions, including separate occurrences of duplicate keys. All replies are immutable tuples.

## Mapping and changes

The source dictionary stores final values. A warm gather uses `tuple(map(store.__getitem__, items))`. The interpreter handles hits through the built-in dictionary method. Only misses enter the Python callback path. A cold plain batch uses `dict.fromkeys` to get distinct keys in encounter order and maps both stages over them. A separate least recently used cache shares the second stage across raw scores.

Watched streams copy the fields and record the distinct fields each key reads. Each field has a set of readers. A frame installs every changed value before evaluation and invalidates the union of the affected sets. A deterministic calculation whose prior reads still match must take the same branches, by induction on the read sequence. Recalculation replaces all subscriptions even when the final value stays equal.

The engine keeps the last ordered frame only if it fits. When a request has more distinct keys than capacity, it tracks the first keys in encounter order up to the limit. It can still use valid older entries for the rest of that request. Remaining misses run in bulk without recording subscriptions that would be discarded immediately. Zero capacity uses only frame-local reuse.

## Two ranking shortcuts

On an unchanged item tuple, a sparse edit can often be handled without gathering a new value vector. The engine indexes membership lazily. If all changed values stay strictly below the old last winner, the answer stands. The full-output version requires every affected value to remain equal.

For a narrow ranking, let the old last winner have value `b` and position `p`. Take all previous winners and add positions of changed keys that rose from at most `b` to at least `b`. Each such key needs at most its first `k` occurrences because later copies already have `k` earlier equals. Sort these candidates by decreasing new value and increasing position. Accept only if the new kth value exceeds `b` or equals it at a position no later than `p`. Every omitted unchanged outsider ranked behind the old boundary. A changed outsider that could cross it was included or has enough earlier equals. A failed test falls back to gathering. With duplicate keys the engine tries at most two promotion searches before falling back.

After a reorder, insertion or deletion the engine uses a different test. An earlier score around rank `2k` is a tentative floor. Built-in `map` and `compress` select all current positions strictly above it. If necessary, successive tuple searches add the earliest boundary ties. When this fills `k` places, lower scores and later ties cannot enter. A stable descending sort of the candidates gives the exact winners. Too few qualifying positions trigger a full sort. The floor can be arbitrarily stale without compromising correctness.

## Costs and limits

For `n` positions and `r` ranking candidates, ordinary gathering and selection take expected `O(n + r log r)` work plus callback, dependency and eviction costs. This counts dictionary operations at expected constant cost. Large integers also incur their own arithmetic and comparison costs. Equal tuples can require a linear comparison. Building a membership index costs one pass. With unique keys, later sparse repairs can gather only old winners and promotions. Duplicate searches can scan the tuple.

With `f` fields and capacity `c`, persistent storage covers the fields, at most `c` source keys, at most `c` post inputs, one fitting frame and up to `c * f` read links. The post cache also caps its length at the signed 32-bit maximum. Temporary space includes linear frame storage. Invalidation visits affected subscriptions and pruning can rebuild all retained indexes.

Changing most values can waste a filtering pass before a full sort. New keys with cheap callbacks can make tracking and eviction costly. The position-aware boundary test can be used independently in a ranking service that already knows which values changed. It requires the same input order and exact updates.

Run `python3 -B check.py` for hand examples and differential tests against fresh evaluation, including moving read sets, very large integers, ties, empty maps, capacity pressure and retained replies.
