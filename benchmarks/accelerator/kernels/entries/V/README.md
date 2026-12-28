# Repairing a ranked prefix after field changes

Create one processor with `make(score, post, initial, k, capacity)`. Call
`apply(items, changes)` once per frame. All replacements take effect
before a calculation. A full reply preserves duplicates and item order.
A ranked reply contains positions, with earlier positions winning ties
on the final value.

## Where changes can stop

The source dictionary stores the final integer directly. A separate
dictionary maps raw scores to postprocessed integers. Watched calculations
accumulate the fields they read in a bit mask. Keys with identical masks
share one list. A key that reads nothing needs no list entry.

If none of the fields read by a key changed, its first read returns the
same value. Induction gives the same branches, later reads and result.
When fields change, detach all affected lists before registering any new
reads. This prevents a key that switches branches from being removed by
a second invalidation in the same frame. Recompute requested affected
keys and discard dormant affected keys. Refresh dependencies even when
two raw scores give the same final integer. Equal final integers need no
further propagation.

An equal item tuple with no affected groups can share the prior reply.
For a different tuple, gather values from the key dictionary, computing
misses on demand. If the entire projected tuple equals the one from the
last full ranking, that ordering still applies even with different keys.

## A certificate for sparse ranked changes

For a small panel keep a sorted prefix of up to twice k positions. The
last position and its score form a boundary. On an unchanged layout,
every untouched outsider still ranks below that boundary. Start with
the old prefix and add positions of changed keys that could reach the
boundary. The position index is built only on a watched repair. It uses
an integer for a single occurrence and a list for repeated ones. Only
the first twice k occurrences per key matter because earlier copies
always win ties.

Sort the candidates by increasing position and then stably by descending
final score. Drop the tail below the old boundary. If at least k survive,
the retained prefix is exact. Otherwise gather all values and rank again.
For example, with scores (9, 7, 7, 6, 6, 5) and k equal to two, the old
boundary is score 6 at position 3. A rise at position 5 to 6 leaves it
outside the prefix. A rise to 7 puts it ahead of position 3.

After a reorder, insertion or deletion, old positions cannot certify
anything. The old boundary score alone can filter a fresh scan. Keep
all higher scores and the earliest twice k ties in the new order. If
fewer than k remain, fall back to a full sort. This separation of an
exact certificate on a fixed layout from a checked hint on a new layout
can also be used by a runtime that already tracks dependencies.

## Costs and limits

For capacity C, the processor retains at most C source keys and C raw
score keys. On source overflow it keeps up to C distinct keys from the
end of the current frame and filters the dependency groups. A full post
dictionary clears on the next miss. Only frames of length at most C are
retained. Zero capacity uses direct evaluation and keeps only the field
values as changing state.

With F fields and G distinct nonempty read masks, retained storage uses
O(F + C) references and up to O(GF) bits for masks, apart from the
integer values themselves. Mask operations depend on their bit length.
A field update can examine all G groups. The first repair can index all
N positions. Later repairs visit affected keys and can sort just the
candidate positions. Full gathering and cache compaction can take O(N + C)
expected dictionary work, excluding callbacks. A full sort takes
O(N log N) comparisons. Temporary dictionaries can hold all distinct
keys in one frame.

Tuple equality can examine every item. Broad changes, frequent eviction
or a falling cutoff can leave little reuse and add work before a full
sort. Cheap callbacks can make even successful bookkeeping costly.

Run `python3 -B check.py` for hand cases and deterministic comparisons
against direct evaluation, including changing read paths, duplicate
positions, empty frames, large integers, cache limits and saved replies.
