# Sharing ordered products across starting states

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
builds a lazy evaluator for trusted inputs. The implementation is
independent of the supplied reference class. It assumes pure deterministic
scans, the adjacent split law, and an associative join with a two-sided
identity. Position and incoming state matter. Items and contributions
may be opaque and unhashable.

## Repeating one position

At a fixed position, one step from a state always gives the same next
state and contribution. Follow these transitions until the count runs
out, a known route is reached, or a state recurs. The first recurrence
identifies a cycle. Pick the recurring state as its anchor. Store the
ordered product from every visited state to the anchor, along with the
distance. Store forward prefix products from the anchor for each possible
remainder.

For example, if the cycle visits A, B, C in order with anchor A, eight
steps from B use the lead B C and two complete laps A B C. All three
starting phases share the same lap powers. An early stop before the
anchor uses cached individual steps. No rotation of a product or
cancellation of a prefix is needed.

For S states and t steps, a cold call uses at most min(S, t) one-item
scans and O(min(S, t) + log(t + 1)) joins. Each scan retains the original
offset. Doubling builds whole-lap powers lazily. Four-bit groups of the
exponent share partial products, and starting phases can reuse the same
whole-lap count. Combining powers in any bit order is valid because
each expands to identical ordered laps. The lead and final prefix stay
on their respective sides.

Through 64 states, direct arrays hold transitions and routes. Larger
machines use sparse dictionaries. Each retained position has up to 128
exact answers, O(S) state entries and bounded power storage per discovered
cycle for 63-bit counts. The position budget ranges from 1 to 128 and
shrinks as S grows. Eviction and edits can force rediscovery.

## Contiguous queries

Long ranges with at most 16 states use a lazy disjoint sparse table after
a first direct read. The highest differing bit of the first and last
whole block indices determines a midpoint. Cache suffixes ending there
and prefixes starting there. A warm interior needs just one join. Scan
partial edges at their actual offsets. Single-state ranges use flat
arrays. For multiple states the left side records each reached entry
state and the right side starts from the actual midpoint state.

With B blocks, directional products occupy at most O(S B log(B + 1))
entries. Sparse edits truncate affected single-state products. Multistate
edits discard the range index. Short ranges and larger state spaces use
direct scans on misses. The exact range cache holds up to 256 pairs.

After sparse edits, whole-array single-state queries maintain a separate
bottom-up reduction tree over the same leaves. Rebuild each dirty parent
once per level. A single edit then affects one leaf and O(log(B + 1))
ancestors. Dense changes discard the index. Replacements commit in order
and invalidate the edited positions' repetition caches. Clearing drops
all summaries and retains current items. Storage bounds count entries.
The costs of individual contributions, slicing and releasing old objects
remain application dependent.

## Checked costs and limits

Run `python3 -B check.py /path/to/interval.py` from this directory. The
checks include opaque values, ordered traces, affine compositions,
duplicate edits, partial blocks, saved replies and counts up to the
63-bit maximum. The diagnostics count callbacks from fresh instances on
1,024 positions with width 16. Triples give scan calls, scanned positions
and join calls, including setup on demand.

| Requests | Reference | Candidate |
|---|---:|---:|
| 17 starts on one 17-state cycle, 2^52 − 1 visits each | 17 / 17 / 1734 | 17 / 17 / 144 |
| 18 shrinking aligned ranges, one state | 62 / 1984 / 154 | 62 / 1984 / 76 |
| Same 18 ranges with two states | 62 / 1984 / 154 | 62 / 1984 / 76 |
| 8 single replacements, each followed by a full read | 71 / 2144 / 99 | 71 / 1136 / 105 |
| 12 midpoint edits, each followed by two overlapping reads | 75 / 2176 / 283 | 75 / 2176 / 414 |

The last pattern repeatedly destroys a long arm. Long transients and
many distinct entry states can also limit reuse. These counts exclude
Python bookkeeping, dictionary and array construction, the first
replacement's full list copy and cache disposal. Fewer callbacks alone
do not determine total cost.
