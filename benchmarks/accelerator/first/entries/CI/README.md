# Reuse repeated integer results and prune ties in the first frame

Consider a display that ranks positions by a grade computed from a category.
With the 128 distinct items 0 through 127, a score equal to the remainder
modulo 4, and a post function that returns its input, the direct calculation
calls each stage 128 times. Here the first stage still runs 128 times, but
only four distinct scores reach the second function. For three winners,
positions 3, 7 and 11 already have the maximum grade. Later ties lose on
position. These are call counts for this example, with lookup, storage and
selection costs still to pay.

## Choosing where to reuse work

There is no training pass. An unchanged list with no field writes repeats
the last answer. If all items in a frame are equal, one evaluation suffices
for a full output. Ranking can return the first k positions immediately.
Other frames below 96 positions go through both stages directly.

For larger frames, the first 48 items guide the choice. The heuristic asks
for at least 12 repeats below 256 positions, five below 768, or two beyond
that. A long frame offers more opportunities to recover the setup cost.

* Repeated items favor a cache of up to 1,024 final values keyed by item.
  Any field write clears it before scoring, even a write to an unused field.
  Conditional reads and changes of branch need no dependency records.
* Otherwise, if the first 48 items match the preceding frame and there were
  no writes, successively smaller slice comparisons extend the verified
  prefix. The algorithm copies only verified values and evaluates the rest.
* In other cases, materialize the needed raw scores once. If their prefix
  meets the same repetition threshold, use a cache of up to 512 post results
  keyed by raw score. This cache survives writes because post depends solely
  on its integer argument.

Pure callbacks and exact equality make these choices safe. The samples only
select a strategy. A previous answer can also be used when the entire raw
score sequence matches, or for ranking when all final values match. Both
caches start empty in every job and evict least recently used entries.

## Stable selection

A single winner is the first maximum. Small frames and large selections
use a stable full sort. Otherwise the first max(32, 4k) positions supply
k provisional winners. Every discarded prefix position already has k
positions ahead of it. Every later value at or below the provisional kth
value also has at least k positions ahead of it, including earlier ties.
Only strict challengers join the provisional winners for the final stable
sort. Within each tie, prefix winners precede later positions and both
groups retain their original order.

## Costs and limits

Beyond the input and returned replies, storage is linear in the largest
frame and the number of fields, plus the bounded caches. The bounds count
entries, so very large integers still cost space. Slice lengths decrease
geometrically. Apart from callbacks and field updates, processing is linear
in frame length with ordinary integer and hash costs, plus at most a full
sort for ranking.

A repetitive opening followed by unique items can cause cache churn.
Distinct inputs can hide repeats late in a frame. Cheap callbacks may cost
less than the sample sets, intermediate scores and lookups. Rising values
can send the entire tail to the final sort. Frequent unrelated field writes
prevent reuse by item even if the result never changes.

The checker independently evaluates every position and sorts by negative
value and then index. It covers both callback forms, changes in conditional
reads, large signed integers, evictions, ties, empty inputs, saved replies
and seeded mixtures of replacement and repeated frames.
