# Ranking repeated scans from one verified block

Use `make(score, post, initial, k, capacity)` and call
`apply(items, changes)` for each frame. The stream copies the initial
fields and applies all replacements before consulting any saved result.
Each answer is an immutable tuple.

## Reuse within a frame

A previous slice length and a few occurrences of selected keys suggest
possible periods. Each proposed length p must pass the exact test
`items[p:] == items[:-p]`. Every position after the first p then equals
the position p places earlier. Induction covers a truncated final copy.
The search tries at most five lengths. It may miss a period, in which
case normal evaluation of the whole tuple is exact.

For full output, repeat the block's values and append the partial copy.
For ranked output, keep only the best k positions in the first block,
or all positions if there are fewer. An omitted position already has k
predecessors under the required ordering. Those predecessors still beat
every later copy of that position. Visit equal-score groups in decreasing
score order. Within each group visit copies in increasing offset order
and positions in increasing local order. Stop after k valid positions.

For example, the block of final scores `(0, 1, 1, 0)` repeated to length
ten produces the first six winners `(1, 2, 5, 6, 9, 0)`. The partial copy
contributes position 9 before any zero can win.

## Reuse across frames

Keep one contiguous slice of at most capacity positions. Try exact
matches at either edge, including reversal, and one interior alignment.
A matching slice carries its values and a stable local ranking. Reversal
requires a separate ranking because equal scores change position order.
Build it on first use. When the slice moves, add its offset to local
positions and combine its leaders with the entries to either side.
The same predecessor argument permits discarding other slice entries.
Stable selection sees the left, middle and right in that order.

A source entry holds its final value and the set of fields actually read.
If none changed, deterministic execution takes the same branches and
makes the same reads. Actual changes invalidate intersecting entries
and conservatively drop the slice if any entry was removed. A new
evaluation records the new dependencies. A separate memo of post inputs
survives field edits because post depends only on its integer argument.

Eviction happens after the current frame has used all prior entries.
The slice's keys have priority, followed by other current keys and then
spare older entries. With a fixed set of D distinct keys, capacity C,
and no invalidation, subsequent frames need at most max(0, D − C)
source evaluations each, regardless of order. For example, alternating
forward and reverse scans of 257 distinct keys at capacity 256 need
one source evaluation per frame after the first. The saved 256 keys
move from the start to the end. With capacity zero only the fields
persist as stream data.

## Costs and transfer

For input length n and verified block length p, the bounded tuple
comparisons and slices cost O(n) work and temporary space. A cold
ranking needs O(p log(1 + min(p, k)) + k) work apart from callbacks
and caching. A warm slice of width w can reduce the selection input
to p − w + min(w, k) entries. Full output still needs n positions.
Dictionary costs assume ordinary hashing. Large integer operations
also depend on operand size.

With F fields and R retained key-to-field dependencies, persistent
storage is O(F + C + R), with R at most CF. Transient evaluation can
add p keys, p post inputs and up to pF dependencies. Field changes
can scan all retained dependencies, and overflow can rebuild the cache.
Irregular scans with cheap callbacks can lose to a direct pass.

The most transferable step is deferring eviction to the frame boundary.
It protects later hits during a scan just larger than the cache. A
runtime can add verified block ranking separately when the output is
position based and only the leading positions matter.

Run `python3 -B check.py` for direct evaluation and stable-sort comparisons,
including short exhaustive words, partial periods, translated slices,
edits on empty frames, changing dependencies and retained replies.
