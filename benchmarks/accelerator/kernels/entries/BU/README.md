# Protect repeated work across streaming sweeps

The processor keeps two independent bounded stores. A source key maps
directly to its final value. A raw score maps to its postprocessed value.
Only source misses reach the second stage. A frame computes each missing
source and each missing post input once, including when capacity is zero.
A frame with only valid source hits gathers the answers directly. No
ordered frame is retained.

## Admission and eviction

The unit of aging is a frame whose combined demand and resident keys
exceed capacity. A long scan therefore ages an idle entry just once.
New keys start with one to three credits according to their frequency
in that frame. A returning key earns five. An all-hit frame records its
touches in a set for promotion just before the next aging step.

At pressure, positive credit buckets move down one level and current
hits move to five. Arrivals compete in decreasing initial credit, in
first occurrence order within each group. An arrival can displace an
idle entry with equal or lower credit. The lowest bucket is a FIFO, so
cold entries eventually leave even under a sequence of small sweeps.
Entries reaching zero join that queue. Other buckets age by rotating
references. No resident scan is required to reduce their credits.

For example, a key at five survives three consecutive sweeps of distinct
single-use keys. On the fourth it reaches one and is eligible for eviction.
A second test with capacity three keeps a returning key and admits the
two most frequent newcomers. The policy can retain a once-popular key
too long. A repeating working set that already fills the store leaves
no room for new admissions while every resident is requested.

## Dependencies and ranking

Changing a field removes the cached answers of all its subscribers.
Each removed answer also detaches from every other field it read.
The key can retain credit while its answer is invalid. With a pure
callback, unchanged answers to every previous read imply the same next
read and final result by induction. Recomputing records the new branch.
Only admitted sources need subscriptions. A skipped admission still
gets the same current field values.

A sampled candidate for a common final score is verified by counting.
When at most one position in sixteen differs, the ranking gathers those
exceptions in position order. When the common score is zero, the final
values themselves serve as the exception flags. The processor stably
sorts the higher scores, emits
the earliest required tied positions as gaps between exceptions, and
sorts lower scores only if needed. A failed sample falls back to a stable
full sort. A single winner uses the first maximum. All paths preserve
duplicates as separate positions.

## Costs and limits

With ordinary dictionary costs, work before ranking is linear in frame
length, changes, executed callbacks and dependency edges visited or
removed, amortized over frames. Each cold queue insertion is charged to
a prior admission or promotion. Draining a large bucket can still cost
a full capacity in one frame. Integer operations depend on operand size.
With n positions and r exceptions, sparse ranking costs O(n + r log(r + 1))
and dense ranking costs O(n log n). A rare tie pattern can make the
counting pass unnecessary overhead.

For capacity C, F fields and D live dependency edges, the logical stored
entries occupy O(C + F + D) space with D at most CF. Python containers
can retain allocation from earlier peaks. Frame scratch uses O(n) entries
plus transient read sets and affected subscribers. Cheap callbacks with
little reuse may favor direct evaluation.

The transferable change is to separate admission from computation.
Choose residents from observed frame demand before tracking dependencies,
then evaluate transient keys without setting up future invalidations.

Run `python3 -B check.py` with assertions enabled for differential,
admission, watched-branch and tie checks.
