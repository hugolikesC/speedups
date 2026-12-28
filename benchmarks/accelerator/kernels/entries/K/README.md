# Stop changes at the first equal result

Use `make(score, post, initial, k, capacity)` from `kernel.py` once per stream. Call `apply(items, changes)` on the result for each batch. With `initial=None` the score takes one integer. With a field dictionary it also takes a reader. A missing rank limit returns projected values in request order. A positive limit returns positions with the largest projected values, breaking ties by earlier position.

## One-shot field subscriptions

The resident dictionary maps each source key directly to its final integer. Each watched field has a set of keys that have read it. A real change consumes that set and marks its members stale. All replacements finish before any computation. Unrequested stale keys keep their old value for comparison and cannot supply hits.

On demand the solver registers every read again, including when a new branch produces the same answer. An old subscription on another field can survive a branch switch. It can trigger an unnecessary refresh once before being consumed. This avoids maintaining a separate dependency list on each key.

A clean key is safe because a first difference in its deterministic execution would require a change to a previously read field. That field would already have marked it stale. Eviction removes keys from every subscription set. A separate bounded FIFO dictionary reuses the pure post function on equal raw scores.

## Propagating only observable changes

For an unchanged request order, refresh just the requested stale keys. If their final integers agree with the previous ones, the saved reply still holds. This test takes place after updating dependencies.

For rankings, a change entirely below the previous last winning value also leaves the winners and their order unchanged. A tie at the cutoff can displace a later position, so this shortcut requires strict inequality at both ends. The retained vector of projected values witnesses the last ranking. Its losing values may be old after such a shortcut, but its winning positions and cutoff remain exact. An equal vector produced by a different request order therefore proves the same ranking without another sort.

The transferable optimization is to register dependencies before testing final equality. This lets an incremental runtime stop propagation at a many-to-one transformation while keeping later invalidation correct.

## Changing batch sizes

If admission would exceed capacity, retain the overlap with the current demand and discard other residents. A batch with too many distinct keys uses temporary storage instead. A mostly distinct expansion to at least four times the resident key count also takes this temporary path once. A consecutive expansion that fits can then enter the cache. A large repetitive batch can reuse its small key set without retaining its order.

Temporary evaluation can borrow clean residents. It groups repeated keys and repeated post inputs independently. When fewer than one in eight entries repeat and the resident table covers little of the possible work, it can map directly over the batch. These choices affect work only. Each grouped result is gathered in the original order, including duplicates.

## Costs and checks

With F fields and capacity C, persistent storage is O(F + C + E) references, where E counts outstanding subscriptions and is at most F times C. Integer sizes vary. No arrays are allocated to the capacity limit up front. At zero capacity only field values and fixed setup survive.

A changed batch of n items can use O(n) temporary space. Order comparison alone can read n entries. Invalidation visits consumed subscriptions, and eviction can scan the entire resident index. Ranking uses stable sorting or a small heap, with linear scans for a single winner or a sufficiently broad maximum. Cheap, mostly distinct work can lose to direct execution because of grouping, tracing and temporary storage. Repeated oversized scans can miss reuse across batches.

Run `python3 -B check.py` with assertions enabled. It checks the four modes against fresh evaluation and independently sorted positions, including branch changes hidden by projection, ties, large signed integers, empty batches, alternating request sizes, retention limits and saved replies.
