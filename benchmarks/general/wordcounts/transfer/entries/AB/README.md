# Ranking vocabulary IDs across complete document revisions

`make(vocabulary, k)` creates a separate callable for one stream. Pass it a complete immutable byte string on each call. Vocabulary entries are distinct byte strings matching `[A-Za-z_][A-Za-z_0-9]*`, and `k` ranges from one through the vocabulary size. The result contains exactly `k` integer IDs, including zero counts when needed. IDs start at zero and follow the vocabulary order.

```python
from candidate import make

rank = make((b"foo", b"_foo", b"foo3"), 2)
first = rank(b"9foo _foo foo3 foo")
assert first == (0, 1)
assert rank(b"foo3 foo3 _foo") == (2, 1)
assert rank(b"") == (0, 1)
assert first == (0, 1)
```

## Choosing how much to compare

An unchanged document returns the previous immutable reply. The first document gets a full count. Later calls use the shorter of the two versions as the source of candidate matches. If it has fewer than 1,024 bytes, or the size difference alone exceeds two thirds of the incoming length, the ranker counts the incoming document in full.

Otherwise it checks up to eight evenly spaced 64-byte samples. Each can match at the same offset, at the offset aligned to the other end, or within 1,024 bytes of its original position. Three misses trigger a full count. Five or six hits select 64-byte blocks to look for short stretches between edits. Seven or eight hits select 128-byte blocks. These thresholds are heuristics. Sample hits never authorize skipping any bytes.

The scan tries the previous displacement, the end alignment and the original position, then a bounded local search. For example, inserting a paragraph can move the entire suffix by more than the local search radius. End alignment can still find that suffix. Successful matches grow by exact byte comparison with steps doubling up to 32 KiB and shrinking on failure. Both cursors advance monotonically, so repeated text cannot be credited twice. The scan can miss genuine matches.

## Why subtraction is exact

Each accepted span starts and ends on a separator included in the span, except where both copies reach the same document boundary. The scan looks at most 128 bytes inward per cut. Without a safe cut it discards that match. This keeps entire identifiers intact even when a block starts inside a very long run or an edit deletes a separator.

The matched spans contribute identical multisets of complete runs. The remaining gaps can therefore be counted separately on each side, joining gaps with a space to prevent fusions. Subtract the old counts and add the new ones. If the shorter version leaves `g` unmatched bytes and the lengths differ by `d`, the two sides contain `2*g + d` raw gap bytes. The scan can stop once this exceeds two thirds of the new length, and the program falls back to a full count. Added joining spaces are outside this budget.

Both paths translate every byte outside ASCII letters, digits and underscore to a space, split on whitespace and count with `Counter`. Leading digits remain attached to the entire run, which cannot match a valid vocabulary entry. Case is preserved.

## Maintaining the order

For vocabulary size `V`, choose the smallest power of two `B >= V`. Sorting the integers `id - count * B` puts higher counts first and breaks ties by smaller ID. The low bits recover the ID, including for negative keys. Python integers allow counts to grow. Only positive counts and the first `k` IDs need keys. Every omitted zero loses to at least those first `k` IDs.

Small updates use binary search and list edits. Moving a key entirely below the cutoff or replacing it at the same rank preserves the reply. If more than `max(8, 2 * log2(B))` IDs change, the program sorts the retained keys once. Earlier replies are immutable.

## Costs and limits

Building the lookup table takes space for all vocabulary entries and work to hash them. Live state also includes one snapshot, the current ranking and one reply. Temporary split results, counts and gap buffers can take linear space in the input. With ordinary dictionary costs, full extraction is linear in document length plus up to `O(R log R)` sorting for `R` retained keys. A single list move can shift `O(R)` references. Producing a fresh answer costs `O(k)`.

The sample budget is constant. Equality testing and match discovery can still read the entire file. Local edits to long, token-rich documents can save much of the splitting, allocation and counting. Repeated passages, scattered changes, long unbroken runs or multiple large shifts can waste discovery work before a full count. Even successful matches can cost more than rescanning short or sparsely tokenized documents.

Run `python3 -B check.py` for an independent regular-expression count and full sort on every reply. The checks include interleaved streams, stored replies, binary data, shifted edits and misleading matches. On the related revisions in one run, 15 unequal transitions sent 9,572 bytes through the two gap counters combined, including joining spaces. Full extraction would have tokenized 109,138 incoming bytes across those transitions. These figures exclude the initial document, exact repeats, discovery, copying and ranking. They measure tokenizer input only.
