# Blocked winner tree

`make((initial, k))` takes a tuple of N integer scores and a fixed result
size, with `1 <= k <= N <= 2**31`. Scores range from `-10**12` to `10**12`.
An ID is a zero-based index. Each `apply` takes a tuple of unique-ID
`(id, new_score)` assignments, commits the batch, and returns a tuple of k
IDs by decreasing score, then increasing ID. An empty batch reads the
current result.

```python
from engine import make

e = make(((4, 7, 7, 2), 2))
first = e.apply(())
assert first == (1, 2)
assert e.apply(((1, 3), (3, 7))) == (2, 3)
assert e.apply(((0, 7),)) == (0, 2)
assert first == (1, 2)
```

## Invariant and updates

Smaller `(-score, id)` pairs win. Split consecutive IDs into blocks of
width W = max(32, k) and pad the binary tree with empty leaves. Each leaf
keeps all its IDs, with the best min(k, size) in order at the front. Each
internal node stores only this ordered prefix. A child can omit an ID
because k IDs in that child already beat it. Sorting the two child
prefixes together and taking the first k therefore suffices.

A nonempty node saves the rank of its last winner. If both ranks of every
changed ID are worse than this old cutoff, the old winners remain intact.
Such changes still update the rank table. They can leave a leaf's tail
unordered, so a leaf refresh sorts the entire block. In a short block
every ID is a winner and any real change triggers a refresh.

For each affected node, keep the smallest old or new changed rank.
Process one level at a time, scheduling each node at most once. A change
discarded at a child cannot pass an ancestor's cutoff because that child
already had k better IDs before the batch. When a winner falls, rebuilding
from the updated children includes newly exposed IDs. The root prefix is
copied to an immutable tuple and reused until the next root refresh.

## Bounds and replay

With B padded leaves, construction takes O(N log W) time. For m assignments
and r refreshed nodes, a conservative sorting bound is O(m + r W log W)
plus O(k) to copy a refreshed root. Here r is at most the smaller of
2B - 1 and m(1 + log2 B). An empty request takes O(1) time. Even one
change can require sorting a whole block and repairing every level.
Large k and widely scattered changes can make this expensive.

Each engine uses O(N) space including scratch. The leaves hold N IDs and
the B - 1 internal nodes hold at most k each, with B less than twice the
number of real blocks and W at least k. The engine retains one reply.

Run `python3 -B check.py` in this directory with CPython 3.10 or newer.
The checks compare against a stable full sort, including ties, exhaustive
binary transitions on five IDs, interleaved engines, retained replies
and randomized batches with seeds 1 and 2.
