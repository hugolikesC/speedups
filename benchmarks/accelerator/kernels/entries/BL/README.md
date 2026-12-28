# Sharing the second calculation across source misses

`make(score, post, initial, k, capacity)` creates an online processor.
Each `apply(items, changes)` installs all field replacements before
returning a tuple of values or ranked positions. Two bounded dictionaries
serve different purposes. The source dictionary stores final answers by
input key. The second stores final answers by the integer returned by
`score`. A change in a watched field can invalidate the first mapping
while leaving the second valid.

## Complementary admission

Early on, repeated intermediate values can pay for the second dictionary
even when every source is new. The first time the source dictionary runs
out of room, use the existing second dictionary for that frame. Then seed
it with up to C projections in order, starting at the first source miss that
could not be admitted, where C is the capacity. This avoids filling both
dictionaries with the same part of a long scan. Later misses fill open slots. A few
extra misses can temporarily use the end of a full dictionary and leave
again in reverse insertion order.

For example, alternate two disjoint panels of C distinct keys each with
capacity C, fixed scores and distinct score outputs. After one pair, the
first panel has source hits and the second has all its intermediate values
resident. Each subsequent pair needs C score evaluations and no post
evaluations. If both panels grow to C + 1, the two dictionaries cover
the first 2C of the 2C + 2 keys. The extra two need both calculations.
Distinct new keys can also reuse the second dictionary directly whenever
they yield the same integer.

A full dictionary keeps its residents through occasional misses. In
frames with no room to admit, add one unit of debt per distinct miss and
subtract four per distinct resident hit, flooring at zero. Clear the table
if debt exceeds the greater of eight and twice capacity. A frame that fits
or admits new keys resets the debt. This permits the intervening misses
of alternating panels without replacing the residents on every scan.

## When post reuse is sparse

Measure saved post calls only among newly evaluated source keys. A frame
saving at least one eighth clears the low-yield count. After at least 64
low-yield projections, pause indexing for eight times the accumulated
volume. After the first overflow, allow the new second dictionary to fill
before pausing. During a pause, probe up to eight incoming scores. A
repetition or resident hit wakes the index immediately. Otherwise use a
direct map. The first overflow always wakes it. These choices are
heuristics. Useful repetition outside the sample can go unnoticed, and
short jobs can pay for two indexes without recovering the work.

## Exactness and costs

Group admitted watched keys by the set of fields actually read. If none
of those values changes, execution takes the same branches by induction
on reads. Otherwise remove the entire affected group. A new calculation
records its new dependencies. Temporary keys use the current fields
directly. A saved ordered input fits in capacity and all its keys must
still be resident. Invalidating any group discards the saved reply.
At zero capacity only the fields and fixed configuration persist.

Both stages restore order and multiplicity after grouping equal keys.
Ranking uses first maximum, stable largest-k selection or stable descending
sort on ascending positions. All results are immutable.

For n requests, dictionary work is expected linear under ordinary hashing,
apart from clearing a table and dependency maintenance. Ranking costs up
to O(n log n). A field change can inspect every dependency group and
remove every dependent key. For F fields, retained storage is O(F + C)
plus the field names in the distinct dependency sets, up to O(CF)
references. Frame indexes take O(n) additional entries. Large integer
hashes, collisions and callback costs are separate. The complementary
admission rule can transfer independently to any pair of pure stages
with separate bounded caches.

Run `python3 -B check.py` for differential checks, including alternating
panels around capacity, periodic projections, changing dependencies,
empty frames, retained replies, large integers and ranking ties.
