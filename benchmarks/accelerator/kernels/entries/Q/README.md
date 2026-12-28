# Delaying indexes for stable batches

Call `kernel.make(score, post, initial, k, capacity)` once and pass each batch to
`apply(items, changes)`. The result is a tuple of final values when `k` is
`None`, or the best `k` positions by decreasing final value, earliest first
on ties. A plain stream uses `initial=None`. A watched stream owns a copy of
its fields and applies every replacement before answering. Both callbacks
must be pure and deterministic.

## When to build an index

A plain first batch of distinct keys that fits the cache keeps its keys and
values in order. A temporary dictionary checks for duplicates. Only a change
of order requires a persistent key lookup. For watched scores the cache
records the fields actually read by each key. When all those inputs match,
a deterministic callback follows the same branches and returns the same
value. A miss replaces its dependencies, even if the final value stays equal.

Real edits first scan the recorded dependencies. Two invalidations each
affecting at most half of a cache of at least 16 keys justify a reverse
field index. Two successive invalidations affecting more than half retire
it. A field proved unused can skip later scans until a fresh read revokes
that fact. Eviction discards the reverse index.

A repeating order of at least 32 positions gets a separate position index
after two invalidations each affecting at most a quarter of the cached
keys. It lists every occurrence of each key. Repairs update all occurrences
and replace immutable replies only when needed.

## Keeping a reserve of ranked positions

When `3 * k < n`, the position index keeps a prefix of up to
`m = k + max(8, k // 2)` positions. The initial sort saves the score and
position at rank `m`. A position qualifies if its score is higher, or equal
with position no later than the saved one. This fixed test makes the prefix
exact after checking only changed positions. Whenever at least `k` qualify,
every outsider ranks below all of them. Sort the qualifying positions in
ascending index order and then stably by descending score. Tighten the
threshold if the prefix reaches `m` again. If fewer than `k` qualify, rebuild
from all positions.

For example, `reserve()` in `check.py` starts with 128 positions scored
128 through 1 and asks for eight winners. Two tail edits trigger a reserve
of 16. A third tail edit changes no qualifier. Raising the last score to 200
then requires ordering only 17 candidates. Later edits force a full refill.

## Surviving a temporary reorder

After an order repeats, keep its index through one different batch between
half and twice its length. Answer that batch from valid cached scores and
temporary work. For small rankings with multiple winners, borrow only
the numeric threshold. Count positions above or tied at it, break ties
at the new positions and fall back to full selection when short. Save
invalidations for the original order. On return, repair their union with
fresh invalidations using the latest fields. A second mismatch releases
the old layout. This one-frame grace period can also protect expensive
indexes in a runtime handling occasional filtered views or previews.

## Costs and limits

For capacity `C`, the two caches retain at most `C` distinct source keys
and `C` distinct post inputs respectively. The single saved order also fits
`C`. At zero capacity, only fields carry data forward. For `F` fields and
`D` live key-field pairs, persistent storage uses O(F + C + D) live entries.
Allocated sets can retain up to O(CF) space for earlier memberships.
Temporary storage can include all current positions and their dependencies.

Under ordinary hash costs, discovering affected keys scans O(D) dependencies
or visits the changed fields and their indexed readers. Removing or building
links also costs work per link. Tuple equality can take O(n). After discovery,
repair visits the invalid keys and their changed occurrences. With `r` such
occurrences, a reserve sort covers at most `m + r` positions. A changed full
map takes O(n) to copy. Full ranking costs O(n log n) in the worst case.
Callback and large integer costs are additional. Broad changes, steep drops
in winning scores and repeated order changes can make bookkeeping costly.
A permanent reorder can pay for temporary work and then repeat it.

Run `python3 -B check.py` for hand cases and seeded comparisons with direct
evaluation and a full position sort. The check is silent on success.
