# Stable top-k with a moving cutoff

Use `kernel.make(score, post, initial, k, capacity)` and call
`apply(items, changes)` on that instance for each frame. Inputs are integer
tuples and absolute updates to a fixed set of integer fields. Pass `None`
for `initial` for a plain unary score, or a dictionary for a score that can
read fields. With `k=None` the answer contains every final value in input
order. Otherwise it contains the best k positions, highest final value
first and earliest position first on ties. Every reply is an immutable tuple.

## What survives an edit

A cache entry stores the final value for a source key and, on watched
streams, the distinct fields its last evaluation read. Reverse links
invalidate every entry that observed a changed field. For a pure deterministic
score, an unchanged read trace gives the same replies at each branch. A
fresh evaluation replaces the trace even when the value after `post` stays
equal. A separate FIFO cache shares `post` by its exact integer input.

When a ranked frame fits the cache and has at least 4(k + 8) positions,
keep an exact sorted prefix of up to k + 8 positions. Let c be its last
score and e be one plus that position. Every omitted position scores below c
or ties c at a position at least e. The reserve allows several leaders to
fall without needing to discover the best item outside the prefix.

For equal lengths, compare blocks and treat changed slots as removals and
additions. For a length change, find a common prefix and suffix by exact
slice comparisons. A splice that replaces the old interval [a,b) and
shifts the suffix by d leaves e unchanged if e < a. Otherwise the earliest
possible surviving hidden tie is bounded below by max(e,b) + d. This
moves the tie boundary even when the old cutoff item disappears.

Shift surviving leaders, add every new slot and consider keys whose score
rose from at most c to at least c. A promoted key needs at most its first
k + 8 occurrences because earlier copies outrank later ones. Keep only
positions above c or tied before the transported boundary. Every unexamined
survivor either loses to this group or has enough earlier copies to exclude
it from the prefix. If at least k qualify, sorting this pool recovers an
exact prefix. Otherwise select afresh. Dense changes, large edits, more
than three promoted keys and an oversized pool also trigger fresh selection.

## Costs and limits

For n positions, C cache entries and F fields, persistent storage is
O(C + F + CF) references in the worst case, including both directions of
the read links. Integer sizes vary. The last order is kept only if n fits
C. Zero capacity keeps just the field state and fixed configuration.
Frame scratch can be linear in n plus the cache and dependency data.

A cold frame scores each distinct key once and builds the caches. These
costs assume ordinary hashing and unit-cost integer operations. Fresh
selection uses a stable heap for a narrow prefix of width w in
O(n log(w + 1)) time or a stable sort in O(n log n). Reusing the same
tuple skips position comparisons by identity. Equal copies, splice detection and up to
three occurrence searches can each scan the frame. A sparse edit updates
multiplicities only at changed slots. Repair sorts m candidates in
O(m log(m + 1)) time. Invalidation and refilling also pay for updated
fields, affected links and callbacks. Overflow can rebuild the live index.
A new full ordered answer costs O(n).

The portable idea is to move a bound on the earliest unseen tie through
an edit. A runtime given exact edit ranges can skip change discovery.
Cheap scores, frequent broad invalidations, dense reorders and frames
larger than the cache can make the extra bookkeeping wasteful. Thresholds
are heuristics. No timing advantage is assumed.

Run `python3 -B check.py` with Python 3.10 or newer. It compares every
reply and saved reserve with direct evaluation and a full positional sort,
checks input and reply preservation, and checks cache bounds and read links.
In the 96-position example with k = 4, dropping eight leaders one by one
shrinks the saved prefix from 12 to 4. The ninth drop refills it to 12.
The splice cases also check both repair and fallback around a tied cutoff.
