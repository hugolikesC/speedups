# Shared read sets and exact positional ranking

The stream composes a pure score with a pure integer projection. Plain and watched streams can return either every projected value in order or the first k positions by descending projected value, breaking ties by earlier position.

## One subscription per dependency set

Each watched key points to a group identified by the set of field names read on its last evaluation. Each field subscribes those groups once, even if thousands of members read it repeatedly. After applying replacements, the union of subscriptions for fields that actually changed identifies the affected groups.

An unaffected key must take the same path. Every read along its old path still returns the same value, so determinism also fixes the next read or return. Keys in a group may produce different values and branch differently. Only their invalidation work is shared. On a stable batch, the loop visits each affected group once and defers moves between groups until all old memberships have been traversed. A changed read set takes effect even if the projected value stayed equal. If all projections stayed equal, the saved tuple remains exact.

A new order gets a fresh dictionary in first occurrence order. Valid key results survive reorders, insertions and deletions. Repeated keys are evaluated once and expanded to their separate positions. Plain streams bypass read tracking.

## Ranking with reserves

When a retained batch is substantially larger than k, the stream can save the first 2k positions and the last one's grade and index. The saved list contains exactly the positions at least as good as this boundary. A sparse edit removes all occurrences of each changed key from that list and admits its current qualifying positions. Only the first 2k occurrences per key matter because all later ones lose to those earlier copies. Sorting positions first and then stably sorting by descending grade preserves ties.

With at least 2k qualifiers, trimming to 2k raises or preserves the boundary. With k through 2k minus one, keeping the old boundary leaves every omitted position strictly worse. With fewer than k, the stream rebuilds. Broad edits also trigger rebuilding. A new order discards the old positional test. The previous grade alone can guide selection if a fresh scan finds enough higher values and earliest ties to fill the window. Otherwise a full sort supplies it.

## Costs and limits

For n positions and u distinct keys, a new order costs expected linear dictionary work plus callbacks for misses and invalidations. Sorting costs at most O(n log n). Equal tuple comparison can itself cost O(n). Stable invalidation visits subscriptions of changed fields and members of affected groups. Tracing costs one set insertion per read plus comparison and occasional replacement of read sets. Changed map output takes O(n) to materialize. Rank repair builds an O(n) occurrence index on first use, then scans the saved window and edited occurrences and sorts the resulting candidates. Widespread edits, many distinct read sets or an unhelpful grade estimate can add overhead to full recomputation.

For capacity C and F fields, retained logical storage is O(F + C + D), where D sums sizes of distinct live read sets. Only the first C distinct current keys are kept. Positional state requires n at most C. A separate post cache trims to the newest half of its budget on overflow. Zero capacity keeps only field data between calls. Frame-local storage can exceed C for distinct values, pending read sets and position lists. Integer costs depend on operand size.

A runtime can adopt the shared field subscriptions without changing its ranker. The essential step is to update membership independently of whether downstream output changes. The checks exercise that case, branch changes, reserve exhaustion, long duplicate runs, changing orders and capacities against fresh evaluation and full sorting.
