# Reusing the previous reply in a batch

A shop requests quotes for the same list of parts after each stock update.
A change to a shelf that none of those quotes used can leave the complete
reply valid. The same shortcut works for a plain calculation when the list
repeats. This implementation retains one row of results inside a call.

## Interface

Call `run(score, post, k, (initial, frames))`. The inputs are immutable
tuples. Each frame pairs a tuple of field replacements with a tuple of
integer items. The replacements take effect before the requests.

An empty initial tuple selects `score(item)` with no replacements. Otherwise
initial pairs field names with integers, and `score(item, read)` obtains
current values through `read(name)`. Scores and `post` must be pure integer
functions. A reader is passed only for the duration of a score call.

Each output row contains the final values in request order for zero k.
For positive k it lists the positions with the largest final values,
breaking ties by earlier position. For example, the best two positions for
values 4, 7, 4 are 1 and 0. Duplicate items keep their separate positions.

## When a result survives

The first calculation needs no training or item index. Plain rows use
nested maps. If both endpoints agree, a count can prove that the whole
row is constant. One calculation then supplies all its values.

Before computing a watched row, the code checks whether the next frame
writes fields and requests the same items. Only then does it record the
fields read by the whole row. A small dictionary fetches each field from
the current state on first access. The lookahead never evaluates a future
request or applies a future write.

Every replacement updates the state, even when a reply is reused. If all
previously read values still agree, a deterministic score follows the same
branches and reads the same fields. This also covers a score that reads
nothing. A changed branch condition invalidates the row. Without a complete
read record, any changed value invalidates it. Rewriting a field with its
current value is harmless.

If the old values remain valid and the item list changes, the code can
reuse equal blocks of 32 items from either end. Matching from the right
also handles insertions and deletions. The two regions cannot overlap.
The middle is recomputed, and the next update is treated conservatively
because a partial calculation lacks the full read record. When the next
frame warrants a fresh read record, the entire row is evaluated instead.

Equal final value tuples preserve the ranking. Otherwise a single winner
uses the first maximum and larger selections use a stable descending sort.

## Costs and limits

For n items, a full equality check or block repair takes linear work in n,
plus the cost of the necessary callbacks. Rebuilding a tuple still copies
references. A fresh ranking costs up to O(n log n) for k above one. Field
updates take expected linear work in the number of replacements. These
bounds count integer operations, whose cost grows with operand size.
Besides the output, storage is linear in the largest row and field count.

Two edits at opposite ends can force a full calculation. One changed
field used by a single item can invalidate every quote. Repeated requests
with frequent relevant writes can pay for tracking without avoiding any
calls. Short unrelated rows may favour a simple loop.

## Checks

Run `python3 -B -bb check.py` from this directory. The reference evaluates
every position and sorts by descending value and ascending index. Tests
cover both calling conventions, edits at block boundaries, changes of
branch, empty jobs, duplicates, large signed values and seeded random jobs.

In the four-frame example in `work_counts`, three rows of 128 items and
one insertion make 513 requested positions. The candidate scores the first
128 and the inserted item. In the control, a field used by all 128 items
changes in each of three frames. All 384 scores are evaluated. These counts
exclude comparisons, field tracking, tuple construction and ranking.
