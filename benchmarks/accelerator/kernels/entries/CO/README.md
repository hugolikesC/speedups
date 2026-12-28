# Reusing translated runs and repairing a ranked prefix

Call `make(score, post, initial, k, capacity)` and submit frames with
`apply(items, changes)`. Each stream owns its field values and caches.
It returns a fresh or previously saved immutable tuple. A map returns
final values in input order. A ranking returns positions, with higher
final values first and earlier positions winning ties.

## Exact reuse

A source entry stores its final value. In watched mode the first evaluation
records the distinct fields actually read. If none changes, the same
deterministic branches and reads recur. A changed field invalidates its
subscribers and removes their old subscriptions. Rebuilding an entry
therefore captures any new branches. Different sources may also share
the pure post step through a second dictionary keyed by its input.

An equal retained input with no invalidations returns its earlier reply.
For a possible sparse edit, short samples suggest an alignment, including
a slide in either direction. The samples only guide the search. The
processor verifies the entire overlap by comparing tuple slices of up to
64 entries and inspecting every unequal block. It repairs all disagreements,
newly exposed ends and occurrences of invalidated keys. An uncertain
alignment, too many edits or more than two invalidated keys sends the
frame through the general mapping path. Even after a rewrite, the final
values may have enough alignment to repair a ranking.

The general path also probes a few short periods. Equality of
`items[p:]` and `items[:-p]` proves each item equals its predecessor
one period earlier. Only the first p entries need mapping. For ranks,
group their offsets by final value, then emit each group across copies
in increasing position order, clipping the final partial copy. For
example, a cycle scoring (9, 2, 9) gives leading positions 0, 2, 3, 5, 6
when there are at least seven positions.

## Keeping an old order through several edits

A full ranking can save its sorted positions as a reference order.
Maintain a cumulative displacement and a set of exceptions in current
coordinates. On a slide, shift the exceptions, remove those outside the
new frame, and add every repaired position. All remaining positions
have the same values and relative order as their surviving references.
Newly exposed positions always enter the exception set, even after
reversing a previous slide.

Only the first k surviving clean positions and all exceptions can win.
Any later clean position already has k better clean competitors. Sorting
the candidates by position before a stable descending value sort restores
the exact tie rule. If the candidate set grows large, rebuild the order.
A same-size edit strictly below the previous winning cutoff on both sides
can keep the entire reply.

For example, after one promotion in a retained 1,024-position order,
a top-eight request needs at most nine candidates to sort. Comparing the
input and assembling the value tuple still involve linear work. This
separation between finding changes and repairing just the affected order
is useful in a runtime that can also obtain exact edits from another stage.

## Costs and limits

For n items, slice checks and copying cost O(n). A full sort costs
O(n log n). With d exceptions the repaired sort handles at most k + d
positions, plus a scan that may skip much of the old order. Periodic
ranking costs O(p log p + k) after verification and mapping. Dictionary
costs assume ordinary hashing. Large integers, callback work and their
field reads cost extra.

With F fields, capacity C and D retained source-to-field edges, persistent
space is O(F + C + D), with D at most CF. The saved frame and reference
order each fit C positions. One call may temporarily hold all distinct
keys, post inputs and dependencies of that frame. Trimming can rebuild
the retained dependency index. At zero capacity only field values persist
as input data. Broad changes and unrelated cheap calculations can pay for
probes, subscriptions and trimming with little reuse.

Run `python3 -B check.py` for direct comparisons, including sparse edits,
moving windows, incomplete cycles, changing dependencies, small capacities
and saved replies.
