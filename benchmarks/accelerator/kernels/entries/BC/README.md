# Stop propagation at the final score or the ranking cutoff

For cheap callbacks, recording every read separately for every key can cost
more than the calculation. On a disjoint working set that fits, the kernel
evaluates each distinct key once and records the union of fields read. A
change to any of those fields invalidates the entire group. This can also
invalidate unrelated keys added later. Recomputed keys subscribe individually
to the fields they read. The source dictionary stores only final scores.
A separate bounded LRU cache shares postprocessing for equal raw scores.

All replacements take effect before evaluation. An unchanged field invalidates
nothing. Each effective edit detaches its subscribers. The kernel reevaluates
requested invalid keys and defers the rest. A branch can change only after a
read on the old path changes, so this covers every possible change of result.
Old subscriptions on other fields can cause redundant work. New reads are
registered even if the final score stays equal.

For an unchanged item tuple, equal final scores stop all further work on the
reply. In ranked mode, take the previous kth score as the cutoff. A change
strictly below it on both sides cannot affect a winner. If other changes stay
strictly above it, all their occurrences remain winners. No cutoff ties move,
so for small k the kernel sorts just the previous winning positions, breaking
ties by increasing index. This needs no occurrence lists. Any change reaching
or crossing the cutoff triggers a full gather. The kernel can reuse a ranking
when the gathered score tuple equals its last fully ranked tuple. Sorting only
the winners clears that saved tuple.

## Costs and limits

For n positions, capacity C and F fields, persistent storage is O(F + C + CF)
entries including subscriptions. Clean and deferred keys together fit C.
Oversized ordered frames are discarded. More than C distinct keys use a
temporary bulk map. Smaller sets that overflow the accumulated cache evict
absent keys and prune subscriptions. Zero capacity uses direct evaluation.

With ordinary hash costs, reusing a retained tuple object skips comparison.
Equal copies cost O(n). An edit visits supplied fields and detached subscriptions,
plus the cost of affected evaluations and their reads. Membership may need
one O(n) build. Gathering costs O(n). Winner repair costs O(k log(k+1)).
Full ranking uses a linear top-one scan, an O(n log(k+1)) heap selection
for small k or an O(n log(n+1)) stable sort.
Temporary storage can reach O(n + CF + F). Large integers, dense edits,
shifting working sets and frequent cutoff ties can erase the savings.

The most portable shortcut is to test both old and new final scores against
the cutoff after updating dependencies. A runtime can use that test with its
existing invalidation index and immutable frame representation.
