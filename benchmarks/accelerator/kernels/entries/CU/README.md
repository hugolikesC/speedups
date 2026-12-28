# Stop propagation at the last observable change

`make(score, post, initial, k, capacity)` returns a stream with
`apply(items, changes)`. Supply `None` for a plain calculation or a field
dictionary for watched scores. With no k, the reply contains every final
integer in input order. With k, it contains the best k positions, breaking
ties by earlier position. Each call applies its replacements first.

## Shared read sets

One dictionary maps a source key straight to its final value. A miss
evaluates the score and consults a second dictionary keyed by the raw
score. Watched misses record field reads in an integer mask. Keys sharing
a nonempty mask share one membership list. There is no object per read
or separate score record per key.

A deterministic callback follows the same branches if all fields it read
still agree. Equal replacements therefore do nothing. A conservative union
of masks can rule out all invalidations in one intersection. Otherwise,
detach every affected list before any callback runs again. This matters
when two keys exchange read sets. With a new item sequence, delete the
affected entries and refill on demand. With the same sequence, refresh
each affected key once and compare the final integers. Always install
the new read set, even when rounding hides a change.

## A ranking certificate

Let c be the previous last winner's final value. All positions above c
win. Positions below c lose. The remaining slots go to the earliest
positions equal to c. If each changed value stays strictly on its old
side of c, membership cannot change. Updates below c alone leave the
entire reply valid. Updates above c require sorting only the k winners.
Restore position order first so that new ties are stable. Any changed
value entering, leaving or crossing the tie class triggers a full rank.

For an unchanged sequence this proof works once per affected key, even
with duplicates. For different sequences of equal length the kernel may
try the same proof position by position. A matching endpoint only prompts
the check. When the full final vector matches a saved one, it has the
same rank even if keys differ. A vector saved before changes strictly
below c remains a valid witness for its original rank. A winner reorder
without a fresh vector discards the witness.

## Costs and limits

For F fields, G distinct nonempty read sets and capacity C, retained
storage is O(F + C) entries plus O((G + 1)F) bits for masks and the
integer payloads. Each group test can touch O(F) bits. Overflow keeps
source keys in the last C positions, filters membership lists and trims
the raw-score dictionary to C entries. A frame longer than C leaves no
ordered snapshot. Capacity zero uses only frame-local dictionaries and
the private field copy.

A fresh frame needs a pass over its positions and temporary space linear
in the frame plus the cache. Ranking uses a maximum for k = 1, a heap
when k² is at most the frame length and a stable sort otherwise. For
an unchanged order, tuple equality can still scan the input. The first
relevant edit after a rewrite may compact away dormant keys. Further
edits scan at most G groups and refresh affected keys. Many distinct
read sets, very wide fields, large integers or frequent cutoff crossings
can make this cost exceed straightforward evaluation.

## Checks

Run `python3 -B check.py`. The phase example begins with six disjoint
256-position frames, each with 128 keys occurring twice. Then four edits
each affect one of 16 groups, or eight distinct scores. The first edit
changes raw scores only. The next changes losing bands. The third creates
a tie among winners. The fourth crosses the cutoff. Eight repeats follow.
The example checks both mapping and ranking against fresh evaluation.
Other cases include moving dependencies, all 125 middle triples of a
five-position frame, capacity zero and one, empty maps and large signed
integers.

A reusable runtime can apply the cutoff proof independently of how it
tracks reads. The required facts are the old and new final values for
every affected position, the last winner's value and stable position
order. A comparison of raw scores alone misses the benefit of many-to-one
postprocessing.
