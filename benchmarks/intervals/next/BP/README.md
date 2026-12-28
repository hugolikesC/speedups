# Preserve the gaps between recurring edits

Use `candidate.make` with the same items, scanner, ordered join, identity,
width and state count as an interval evaluator, preceded by the base class.
The candidate implements its own storage and operations. It assumes valid
sequential calls and pure callbacks obeying the split law. Empty queries
and zero repetitions return the incoming state and identity. Replacements
commit the last value per position. Clearing releases cached work and
retains the current items.

## Two levels of reuse

The first long read builds summaries for the aligned blocks it visits
and their requested ancestors. Partial edges use the scanner directly.
A change removes the affected leaf and its ancestors, stopping at the
first absent node. Every cached parent required its present children,
so this preserves every unaffected subtree even in a scattered batch.

Up to 32 exact interval and input-state combinations retain their latest
answers. Binary searches on the sorted edit positions identify which
intervals changed. Each tracks up to 64 changed positions, limited further
to one per 16 items on average. Denser changes evict that record.

If two successive revisions share at least half the positions in each,
partition the interval at those common positions. For example, writes at
20 and 90 in a 150-item range leave three gaps of lengths 20, 69 and 59.
On the next such revision, a stateless query scans just the two new items
and joins five pieces in order. Contiguous changed positions share one
scan. A few additional writes retire only the affected gap summaries.
If most changes move outside the learned positions, return to the tree.

A gap stores up to four answers by incoming state. Its items and offsets
remain unchanged until a write touches it. Matching the incoming state
therefore suffices for reuse. A different state may require recomputing
the gap. Each piece passes its outgoing state to the next, so the split
law gives the original answer even for order-sensitive joins. No item or
contribution equality test is required.

Repetition uses separate power tables local to each item index. Each
doubling starts its second half in the state reached by its first half.
All visits retain the original offset. Replacing an item drops its power
table. A cold count c uses at most S one-step scans and O(S log(c+1))
power entries for S possible states.

## Costs and limits

A cold full query over B blocks scans every item and pays for up to B−1
joins. The first real change copies the input tuple to a list. For d
distinct changes, sorting costs O(d log(d+1)) and invalidating tree nodes
costs O(d log(B+1)) plus releasing cached entries. Each retained interval
adds two endpoint searches at most and bounded tracking work. A stable
partition with p scattered points and matching states reads p items and
uses at most 2p joins per revision. Building it can require extra scans of
unaligned edges.

The tree holds O(B + 16384) entries. A power cache exceeding max(512, 2S)
state rows clears at the end of the call. Each row has at most 63 pairs.
Summary sizes and callback costs remain application dependent. Cheap
scans, many changing states, frequent new query bounds and one-off reads
can make the bookkeeping unhelpful.

## Reproduce the work counts

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with Python 3.10 or later.
The sum example uses 8,192 items, width 64 and a full query after each
batch. Each entry below gives scanned items, scan calls and joins.

| Phase | Queries | Original | Candidate |
|---|---|---|---|
| Cold read | 1 | 8192 / 1 / 0 | 8192 / 128 / 127 |
| Learn eight positions | 2 | 8704 / 136 / 166 | 1024 / 32 / 94 |
| Same eight positions | 16 | 8192 / 128 / 624 | 128 / 128 / 256 |
| One extra moving position | 8 | 4608 / 72 / 331 | 1080 / 88 / 187 |
| Change alternate blocks | 1 | 8192 / 1 / 0 | 4096 / 64 / 127 |
| Eight fresh draws per batch | 12 | 13824 / 216 / 556 | 6144 / 96 / 468 |
| Entire stream | 40 | 51712 / 554 / 1677 | 20664 / 536 / 1259 |

The cold read shows the upfront cost. The last phase follows the
alternate-block update, which resets the original index. Counts exclude
Python dispatch, storage management, sorting and slicing. Separate tests
exercise opaque inputs, ordered joins, overlapping edits, clipped blocks,
state changes, huge counts and saved answers.
