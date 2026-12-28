# Stable top k with a reserve and a fixed cutoff

`make(score, post, initial, k, capacity)` builds one stream. Each call to
`apply(items, changes)` returns a tuple of final values for a full map or
a tuple of winning positions for a ranking. The stream owns its field
dictionary. A retained input and every returned reply are immutable.

## Finding affected positions

Each source entry holds its final value. A separate memo shares post results
across equal raw scores. Watched evaluations collect distinct reads, including
routing fields. Sources with the same read set share one group in a reverse
index from fields to groups. Changing several fields detaches each affected
group once. An untouched evaluation must still follow its old path by
determinism, since every read along that path still returns the same value.
Reevaluation records the new path even when its final value stays equal.
An identical retained frame with no invalidations can reuse its reply.

For an equal-length ranked edit, save the old final values at substituted
positions before deleting stale sources. On a sparse field edit build or
reuse ascending occurrence lists for the current frame. Skip substitutions
in those lists and handle each separately. This partitions simultaneous
edits without scoring departed keys or moving a position twice.

## Maintaining winners

For length n, the integer `i - n * value` orders positions by decreasing
final value and increasing index. Its remainder modulo n recovers i.
Fresh selection retains up to m = min(n, k + floor(sqrt(n))) winners if
the frame fits. Every code at or below the last admitted code is present.
When m equals n there is no cutoff.

Remove old codes and insert new ones on the admitted side by binary search.
For duplicates, stop at the first index where both codes exceed the cutoff.
All subsequent indices must also miss. Tighten the cutoff on overflow and
leave it fixed on contraction. The retained prefix remains exact while at
least k entries survive. Rebuild the reply only if a move could change a
winning position. If fewer than k survive, discard the prefix and reselect.

The repair budget is B = max(2, floor(n / m)). More than B substitutions,
more than B moves touching the prefix, a length change or more than n / 3
stale sources trigger fresh selection. Even an abandoned repair shifts at
most O(B(m + B)) = O(n) list entries. A fresh selection uses a stable heap
selection for widths up to n / 8 and a stable sort for wider prefixes.
A frame too large to retain needs only k winners.

## Costs and limits

With ordinary hashing, charge for replacements, affected reverse links,
detached group memberships, callback work on misses and recording reads.
Tuple comparison, substitution discovery and building occurrence lists can
each scan n items. A changed reply costs O(k) to emit. A fresh map visits n
positions. Fresh ranking adds O(n log(w + 1)) worst-case work for width w,
including the sort when w exceeds n / 8. Large integer operations have
additional bit costs.

For F fields, capacity C and D field memberships across distinct read sets,
persistent live entries use O(F + C + D) space, with D at most CF. Scratch
space can add O(n) entries and the dependencies of new keys before trimming.
On overflow, rebuild source groups from the last C positions and clear an
overflowing post memo. Duplicates can underfill that tail. At zero capacity
only fields survive as stream data.

Short, cheap maps can lose to tracing overhead. Rapid turnover can repeatedly
pay for indexing, trimming and selection. A transferable optimization is to
keep a fixed admission cutoff across demotions, so the runtime can skip
whole duplicate tails and delay searching for replacements until the
reserve runs out.

`check.py` compares complete replies against direct evaluation and sorted
positions. It also checks retained dependencies, cutoff membership, cache
bounds, old replies and input ownership.
