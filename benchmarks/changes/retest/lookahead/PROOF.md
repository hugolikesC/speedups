# Why the current frame can help without costing an LRU hit

Assume one positive capacity *K* measuring results, each with its read
certificate. All entries fit this unit charge. Every miss must be admitted,
the order is fixed and every edit precedes the entire list of requests.
No field changes during service. A hit updates recency. Ties in the
farthest-next-use rule are broken by evicting the least recently touched
entry. Only IDs with no further occurrence in the frame can tie.

## Equal boundaries

Suppose both caches start a frame in the same order, oldest first. Picture
one virtual reference to each starting ID in that order, followed by the
actual request list. Ordinary LRU finishes with the last *K* distinct IDs
of this combined list, or all of them if fewer, ordered by their last touches.

Consider one such final ID *x* just after its last touch, possibly virtual.
It is resident. If a later miss on *y* evicted it, each of the *K − 1*
other residents would have either another occurrence still ahead or,
by the LRU tie rule, a more recent last touch than *x*. All of them would
occur after the last touch of *x*. Together with *y*, which was absent,
that gives *K* distinct later IDs, a contradiction. Thus all the required
IDs survive, and their relative order is given by those same last touches.
When fewer than *K* IDs appear, no eviction is necessary.

## Pointwise inclusion of hits

Take any occasion when the panel policy misses an ID *x*. If *x* was
initially absent and has not yet occurred, LRU also misses. Otherwise
the panel policy must have evicted *x* since its previous touch. At that
eviction the next use of *x* was known and finite. The other *K − 1*
residents must all have their next use **strictly before** that of *x*.
The new miss causing the eviction is a distinct *K*th ID also touched
before *x*. This forces a miss under LRU. Equivalently, the panel policy
keeps every individual LRU hit, including among repeated IDs.

The two arguments start from a common cache. To extend them to a stream,
maintain the invariant that a resident's recorded fields have not changed
effectively since evaluation. A missing read counts as a field. Every
effective change invalidates every dependent entry, including in an empty
frame. Determinism therefore forces the same result and the same reads
on a hypothetical fresh evaluation. Induct over the reads, since the
preceding answers determine the next field. Hence at a common boundary
both caches have equivalent certificates. The next edit removes exactly
the same IDs and preserves the order of survivors. Induction starts from
two empty caches and proves the claim at every request position.

## Minimum calls given the starting cache and this frame

This is the classical farthest-in-future eviction rule applied to one
frame. Consider an optimal plan that agrees up to a full miss and then
evicts *b* instead of the rule's choice *f*. Keep *b* instead of *f*
and otherwise copy the plan. If the original plan evicts *f* before
either is touched, discard *b* there and the caches agree. If neither
is touched before the end, the exchange costs nothing.

Otherwise *b* is used first and the modified plan saves a miss. From
then on retain the original plan's entries except for *f*, dropping any
extra entry left over from the hit. If the original plan discards *f*
the two caches agree again. If *f* is requested first, use the free
slot and spend at most the saved call. Dropping a spare entry early is
only a convenience in the proof. It can be kept until its slot is needed.
Repeating this exchange gives an optimum agreeing with the rule throughout.

This conditional optimum says nothing about the best choice of starting
cache for the next frame. With capacity two, `[A,B]`, `[C]`, `[A]` and
no edits, the first two frames leave the panel rule holding B and C.
It needs four calls overall. Evicting B on the middle frame costs only
three overall. Changing the last frame to `[B]` reverses the advantage.

## Implementation

Before the first full miss the implementation needs no forecast. At that
miss it scans the unserved suffix backwards to find each ID's next position.
The ordered dictionary holds residents with no later use, oldest first.
The other residents live in a dictionary indexed by ID and a max heap of
next positions. Serving an ID consumes its current position and pushes
another if needed. A stale position left in the heap is at or behind the
current request. Every live position is strictly ahead. When the ordered
dictionary is empty and eviction is needed, at least one live position
exists, so the maximum heap position must be live. All residents return
to the ordered dictionary by the frame boundary.

For a list of length *m*, planning and serving cost at most
O(*m* log(*m* + 1)) dictionary and heap work with expected constant-time
hash operations. Temporary per-frame scheduling storage is O(*m*).
Evaluation, read tracking, edit processing and unlinking dependencies
are additional. None of these bounds equates call savings to elapsed time.
