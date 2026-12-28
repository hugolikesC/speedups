# Propagating changes through watched scores and ordered results

The stream keeps a table from each resident source key to its final integer. A separate table maps raw scores to their transformed values. This allows two different keys to share a transformation and lets a source hit answer directly even after its raw score leaves the second table. Both tables belong to one stream.

## Subscriptions in both directions

Each field gets a subscriber dictionary on its first tracked read. The entry for a key contains the name of the previous distinct field read by that key. One shared dictionary records the last field for each key with dependencies. This lets the same dictionary entries support two operations.

* Starting from a changed field, enumerate the keys that used it.
* Starting from an invalidated key, follow the names backwards, popping its entries until the chain ends.

For example, a calculation reading route, east and route again has two entries. Its head is east, the east entry points to route, and the route entry terminates the chain. The repeated read leaves both links intact. There is no separate list of dependencies per key. Names are shared across readers.

The stream installs every replacement and unions subscribers of fields whose values actually changed. A key outside that union will obtain the same answer on its first read. Inductively every later read and branch will also be the same because the score is pure. Affected keys lose all their old subscriptions before reevaluation. The new chain is retained even when the transformed value stays equal. For example, a switch from east to west may produce the same displayed band today while changing which field matters tomorrow.

## When the answer can stay in place

With equal item tuples that fit the capacity, every watched resident is active. Recompute each affected key once. If no final integer changes, reuse the entire previous reply. A change in item order instead triggers a fresh gather by key. Repeated positions appear independently in the result.

For ranked replies, compare changed values to the previous kth score. A key strictly below it both times cannot affect any winner. A key strictly above it both times keeps every occurrence in the winning set. If all changes satisfy those tests, only the old winners can need reordering. Sort them by decreasing new value and increasing position. The cutoff stays unchanged. For one affected key, a move between a lower score and an exact tie is also harmless if its first occurrence is later than the previous cutoff position. Other boundary changes trigger fresh selection from all positions.

## Bounds and trade-offs

For capacity C, each table keeps at most C distinct entries. An oversized frame uses temporary entries for excess keys without subscribing them. The retained source entries are the first C in insertion order. A post table overflowing its limit keeps the most recent half-capacity of insertions rounded up. Capacity zero clears both tables after every frame. Ordered items and replies are retained only when the whole order fits and C is positive.

For F fields and E live read edges, logical persistent storage is O(F + C + E), with E at most FC. Dictionary allocation can retain earlier high-water space up to O(FC + F + C). Integer sizes also matter. An n-item gather needs O(n) temporary space. With ordinary hash costs, edits visit subscribers of changed fields and unlink the old edges of invalidated keys. Comparing equal item tuples can still examine n entries. Fresh ranking uses a maximum, a bounded heap or a stable sort. A winner-only sort costs O(k log k).

Rapidly changing item sets, shared fields read by nearly every key and cheap callbacks can leave too little work to recover tracking costs. The two-way subscription entries can transfer independently to a runtime that already handles eviction and ranking. Unlink on eviction as well as invalidation.

Run `python3 -B check.py` for direct comparisons, retained answers, private subscription checks and exhaustive small ranking ties.
