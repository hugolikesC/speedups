# Expire cached scores at the next relevant field edit

This method uses a complete batch of frames. It suits long stretches of the
same item order with occasional changes to a few inputs. Each call starts
empty. It inspects the supplied edits and a small sample of upcoming items
without evaluating either callback ahead of a request.

## Scheduling work

For watched scores, a forward pass links each effective replacement of a
field to the next one. Rewriting the same value has no effect. Before a
frame is scored, its replacements take effect and the links advance. Each
read during scoring can shorten that item's lifetime. The earliest future
edit of any field read schedules one expiration, if such an edit exists. Plain
scores and scores calculated after the last effective edit need no tracking.

Until that date, the same item must follow the same conditional branches.
Every earlier read produces the same integer, so the next read or return
value is unchanged. At expiry the item leaves the cache if absent. If
needed, its score runs again with current fields. Recording a fresh
lifetime matters even when a branch switch leaves the displayed result
unchanged. The new branch may depend on different fields.

## Adapting to revisions

A new item order calls for a set of distinct items and a check for cache
misses. An unchanged order with no expirations reuses the whole reply.
Sparse edits affecting at most one eighth of the distinct items can use
a position index built on demand to patch every occurrence. Copying the
result into a tuple preserves earlier answers.

For a ranked reply, changes strictly below the previous cutoff on both
sides cannot displace a winner. A change touching that boundary triggers
a fresh ranking from current scores. Stable descending sorting preserves
position order on ties. A single winner uses the first maximum.

If at least three quarters of positions require distinct evaluations, the
method can bypass caching for that frame. It does so on the last frame,
when none of the next frame's first four items occur here, or when a
field that caused widespread expiry keeps changing on successive frames.
These hints only control how much work to retain. Reordering items can
mislead the sample, and a formerly important field can lose its influence.

## Work and limits

In the repeated layout check, 16 distinct items each appear twice. After
the initial frame, each of 32 edits changes one item's field. This requires
16 initial score calls and 32 renewals, compared with 1,056 calls for a
full positional calculation across 33 frames. Both paths return all
requested positions.

With ordinary dictionary costs, setup is linear in fields, frames and
reported writes. The cache can grow to the number of distinct items seen.
There is at most one pending expiration per cached item. Each tracked read
adds a lookup and a comparison. Tuple equality can still inspect every
position, a changed full reply takes linear space, and a fresh ranking
can take O(n log n) work for n positions. Frequent broad changes, cheap
callbacks and very short jobs can leave little benefit after setup.
