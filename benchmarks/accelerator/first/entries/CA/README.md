# Reuse across a job and stop at a tied maximum

Each job starts empty. A single frame of up to eight items runs directly to avoid building caches for a small batch. The other jobs keep two kinds of answers. An item hit supplies its final value. On an item miss, equal raw scores share the result of the pure second stage, even across field changes. For example, measurements rounded to the same integer need just one conversion for that integer.

## What can stay valid

In a watched job the first edits apply before the first calculation. A pass over the remaining edit names records each field's last update frame. A field with no future edits needs no tracking. If all fields are fixed, both watched and plain calculations can use a memoized function with ordinary map.

For changing fields a dictionary computes missing items during lookup. A single bulk lookup gathers a batch in position order, including duplicates. Each score call registers its item in a set for every field read that still has a pending edit. A changed value evicts that set of items before the current batch. Repeated reads add just one membership. The final edit retires the field even if its value stays the same.

If all prior reads still agree, a deterministic calculation follows the same branches and obtains the same answer. A changed branch selector was itself read, so its change forces another calculation. Old subscriptions to other fields may survive a branch switch. They can cause extra evictions. When a set is at least as large as the item cache, clearing the cache can also evict unaffected entries. Both choices are safe because a missing entry is computed from current fields.

## Order and work

An equal consecutive request with no invalidation reuses the last reply. Equal final value tuples also share their ranking when the underlying requests differ. A single winner is the first maximum. When all values tie the answer is the first k positions. For k up to one eighth of the frame size, the selector tries collecting k maxima using successive forward searches. Search intervals are disjoint. If there are too few maxima, a stable descending sort preserves ascending positions within each tie. Larger selections use the same sort after the uniform case. The size thresholds are heuristics.

With ordinary hash costs, setup and lookup work is linear in initial fields, edits, requested positions and actual field reads, excluding callback bodies and ranking. Removals can be charged to prior subscriptions or cache insertions. Ranking a frame of n items costs linear work on a successful shortcut and at most O(n log n) otherwise. The last ranking retains one value tuple. Other working storage covers current fields, cached items, distinct raw results, subscriptions and a frame of temporary data. These tables can grow for the entire job. Large integers and hash collisions can raise costs.

Distinct cheap scores with little repetition pay for two tables. Frequent global edits can force every score to run again. A unique maximum with several requested winners can add a scan before sorting. Neither cache survives a job.
