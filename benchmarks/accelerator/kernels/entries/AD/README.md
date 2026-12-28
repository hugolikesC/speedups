# Updating repeated keys after projection

Use `make(score, post, initial, k, capacity)` once and call `apply(items, changes)` in stream order. Plain and watched streams can both return full tuples or ranked position indices.

## Where propagation stops

The cache stores each key's final value. Watched scores also register the fields actually read, with a reverse index from fields to keys. Apply all replacements, ignoring equal writes, then revisit the union of affected readers. If every previous read still agrees, determinism ensures the same path through the score. Evict stale keys outside the current request.

Always refresh the read set on reevaluation, even if the result after `post` stays equal. For example, a switch can change the source from 17 to 18 while both project to 1. A later update to 31 on the newly selected field must reach every copy of the key. The implementation evaluates unknown post inputs exactly. It assumes no threshold shape or monotonicity.

This separation is transferable. Record changes to dependencies immediately, compare results at the last observable stage, and construct a position index only when an edit reaches that stage on a repeated sequence.

## Stable order

Exact tuple equality permits reuse. With no visible edits the previous tuple remains valid. For a partial map edit, build position lists once, patch only the edited groups in a private buffer and freeze a new tuple. A change to every group uses a fresh map.

For sparse ranked output, one heap stores the first position of each key, ordered by decreasing projected value and increasing position. A changed group gets one new head. Obsolete records are discarded by identity, with rebuilding to bound heap size. A temporary heap merges the next positions of groups already selected with the remaining heads. This always exposes the best remaining position, even across tied groups. Restore the extracted heads afterward. Only the first k positions per key can win.

The reply survives edits strictly below the previous last winner. Ties also qualify if the group's first position comes later than that winner. Keep any existing heap current in either case. A changed order rebuilds the answer. Dense ranked selections with 3k at least the frame length use stable sorting on competitive edits.

## Costs and limits

For n positions and d distinct keys, equality can scan n entries. A new order costs linear expected grouping work plus cache maintenance and up to O(n log n) sorting. Building position lists costs O(n). Patching p slots costs O(p) plus O(n) tuple copying. After setup, a ranked update with e edited groups and a new selection costs amortized O((e + k) log(d + 1)) heap work. Add touched reader lists, dependency maintenance and callback costs. Broad changes and frequent reordering can make tracing and indexing wasteful.

With capacity C and F fields, retain at most C source keys, C post inputs and one frame of length at most C. Reader edges can reach CF. Overflow keys use temporary space without tracing. Post overflow retains the newest half of capacity rounded up. Temporary storage is linear in frame size plus cache and dependency storage, counting integer objects as units.

Run `python3 -B check.py` for hand-calculated ties, a hidden threshold, randomized differential checks and cache bounds.
