# Protecting a recurring batch from one-off sweeps

Create a stream with `kernel.make(score, post, initial, k, capacity)`.
Call `apply(items, changes)` with the complete tuple and any absolute
field replacements. Use `initial=None` for a plain score or supply a
dictionary for a score that reads fields. Leave k as `None` for all
final values, or supply a positive k for the winning positions. Callbacks
must be pure, deterministic and total, with plain integer results.

## Credit per frame

A source entry stores the final value. A separate store maps raw scores
to post results. Both pin all requested residents before admitting any
miss, so a stream of new keys at the front cannot evict hits at the back.
Misses are shared within the frame even when they will be discarded.

New entries start cold. Each later frame requesting a resident adds a
credit, capped at two. A frame needing more space first evicts absent
cold entries in insertion order. Other absent entries spend one credit
under pressure, regardless of sweep length. New entries fill free slots
in request order. Post credit applies to raw scores actually needed
during score evaluation.

A small edit gets one exception. If the previous order was retained,
the new frame fits and there are at least two resident hits per missing
key, the source store can also retire absent credited entries, lowest
credit first. This lets a single insertion and deletion preserve a
complete replay even at capacity. Identical replays accumulate their
credits in one small counter until the order changes.

## Exact updates and ranks

Each retained watched score records the fields it read. If those fields
are unchanged, induction over the reads gives the same next field, value
and final result. Changed fields identify affected keys by reverse links.
Absent affected entries are dropped. Present ones get fresh links even
if their final value stays equal. All writes precede this evaluation.

The last order and reply are kept only for a fully resident frame that
fits. For an unchanged order, a changed loser stays irrelevant when
both its old and new values fall below the kth value. Equality is also
safe when every occurrence comes after the old kth position.

For a small edit in a long ranked frame, exact tuple comparisons verify
an unchanged prefix and a shifted suffix. Rank the surviving winners
and every position in the new middle. Every omitted survivor either
scores below the old cutoff or ties it strictly after the old kth
position, adjusted for the edit. If that position was deleted, use the
end of the new middle as the tie boundary. The shortcut succeeds only
when the new kth candidate beats this bound. Uncertain cases, including
changes that could break the bound, use a full stable sort.

## Costs and checks

For capacity C and F fields, storage is linear in C plus F and the
dependency index, which can require C times F links. Capacity zero
retains only fields and fixed configuration between frames. Temporary
space also scales with frame length. Pressure can scan the full cache.
An accepted edit sorts at most k plus 32 positions. For n inputs,
finding the edit still takes up to linear work before a possible
fallback to an O(n log n) sort. Tracking can outweigh cheap callbacks.

Run `python3 -B check.py`. With four slots, three visits to four keys,
two disjoint twelve-key sweeps and a return give 28 source misses versus
32 for immediate LRU admission. Following the same warmup with four
visits to a disjoint four-key set gives 16 versus 8. These counts omit
bookkeeping and establish no timing benefit. The transferable rule is
to pin current hits and spend credit once per competing frame. A long
sweep then has a bounded effect on the next request.
