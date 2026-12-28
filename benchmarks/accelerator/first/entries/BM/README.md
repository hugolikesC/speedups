# Choosing where to reuse work from a short prefix

A repeated item can skip both functions. Different items can also produce
the same score, in which case only the second function can be skipped.
The decision uses the current job. There is no separate trial run.

For batches of 16 to 2,048 positions the first probe examines at most 64
items. A dictionary is worth trying when at least one eighth of the prefix
repeats, or when there are at least three repetitions in the prefix of a
batch of 256 or more. A second signal is that at least half the distinct
prefix keys also occurred in the previous sampled prefix. That signal is
ignored after a real field change in a batch replacing more than a quarter
of the fields. These thresholds are heuristics.

When either signal fires, a positional lookup computes missing answers on
demand. With overlap and unchanged fields, the previous short frame can
supply the starting entries. Otherwise the direct path scores the prefix
once and applies the repetition test to those raw scores. It feeds the
saved scores and the remaining stream through either the post function
or a dictionary of post results. For example, consecutive item numbers
can yield just four different scores. This path can share the four
conversions without building an item index.

## Validity under edits

Replacements take effect even on empty requests. Tracked item misses
register the item under each field read. An effective change removes the
registered answers before the next lookup. If no prior read changed, a
deterministic callback gets the same answers up to each branch and must
therefore follow the same path. A recomputation records its new reads
even if the result is equal. Old registrations under other fields can
cause extra removals, which only cost work.

The read budget covers 8,192 calls per index, including repeated reads.
When the budget runs out, even partway through a callback, the next
effective change discards the entire index. The same rule protects
untracked and seeded answers. Post results depend only on their exact
integer inputs and remain valid across field changes.

Equal item tuples with unchanged fields can reuse the last bounded reply.
Equal final value tuples can reuse its ranking. All ranking paths preserve
positions, including duplicates. The first maximum wins a single place.
Stable descending sort or stable heap selection preserves the smaller
position first on ties.

## Costs and limits

Each dictionary retains at most 2,048 entries between frames. It can
grow by at most another 2,048 during a lookup before being cleared or
discarded. Additional storage includes the fields, bounded read records,
one previous bounded frame and the required replies. Larger batches
stream directly, using up to O(k) temporary entries for ranked results.

With ordinary hash and integer costs, mapping work is linear in positions
plus callbacks, edits and visited read registrations. Each registration
can be removed once before it must be recorded again. Sorting n positions
costs O(n log n), finding the first maximum costs O(n), and large ranked
batches cost O(n log(k + 1)). Large integers or hash collisions can add
work.

A repetitive prefix followed by fresh keys can pay for two dictionaries
with few hits. A long cycle can look unique in the prefix. Tiny batches
skip both probes, and very large batches give up internal sharing to bound
working storage. Cheap functions and frequent invalidations can favor a
direct loop.
