# Reusing word counts between complete document snapshots

Call `make(vocabulary, k)` once per stream and pass each complete byte string
to the returned function in order. The vocabulary is a tuple of distinct
ASCII identifiers. Its order defines the permanent IDs. Each answer is a
plain tuple of the first k IDs by descending count, breaking ties by
ascending ID. The stream retains only the last document, two cut lengths
when available, the current counts and ranking, the latest answer and a
dictionary from vocabulary words to IDs.

This design targets short sessions with a stable surrounding document.
Consider a list of products where the user keeps editing one description.
After locating that field once, the function can often verify the same
unchanged ends with two byte comparisons, even when the field grows or
shrinks. No edit positions are supplied by the application.

## Finding a safe region to recount

The first snapshot uses a full regular expression scan and a Counter.
There is no block index to build. A byte-identical repeat returns the
previous tuple. On a change, the function first tries the last cuts if
both gaps fit within 96 bytes. It verifies the entire prefix and suffix
against the preceding snapshot and checks that they cannot overlap.

If those cuts fail, the function compares 24 bytes at each end. Starting
from each matching end, it extends the verified region by binary search.
Each successful step compares only the additional part. Stopping within
24 bytes of the boundary can leave extra common text in the gap. Only
verified bytes are ever skipped. The suffix is aligned at the end of
each string, so an insertion can shift it without defeating the check.

Next, the left cut retreats past any identifier bytes to its left. The
right cut advances past any identifier bytes to its right. Each retained
end is then either empty or adjacent to the gap through a separator.
These separators are identical in both snapshots. Reusing the cuts
requires checking the retained bytes again, preserving this property.

For example, deleting the space in `foo bar` must subtract both old
tokens and add `foobar`. The cuts ensure no run crosses either boundary.
Removing the leading digit in `9foo` also recounts the whole run. The
regular expression collects maximal runs of ASCII letters, digits and
underscores. Every run starting with a digit misses the vocabulary in
full because valid vocabulary entries begin with a letter or underscore.
Non-ASCII bytes are separators. Matching preserves case.

If either snapshot is shorter than 96 bytes, the length difference exceeds
half the new length, neither end matches or the combined gap lengths
exceed three quarters of the new length, the function can use a fresh
scan. The size thresholds are heuristics. A fresh scan is always correct.

## Updating the answer

The counts for the retained ends cancel exactly. Subtracting the old
gap's occurrences and adding the new gap's occurrences therefore updates
the previous counts to the new totals. Identical lists of runs need no
count changes. Counts are Python integers.

Only positive counts enter the sorted list of pairs of negative count and
ID. For up to 16 distinct vocabulary IDs in the two gaps, binary search
locates each old pair for deletion and the new pair for insertion. A
score change that leaves the ID in place preserves the entire ID order.
Moves outside the first k positions cannot affect the answer either.
Entering or leaving the positive list within those first k positions
always triggers a new tuple. Larger sets of affected IDs use a single
sort when counts change.

If fewer than k IDs are positive, missing IDs fill the remaining places
in ascending order. Among the first k numeric IDs at least k minus the
number of positive IDs have zero count, so that prefix suffices. No
returned tuple is ever mutated.

## Costs and checks

Construction indexes all vocabulary entries. A full scan processes all
input bytes and sorts P positive entries in O(P log P) work. Discovery
can still compare a linear number of bytes, including long unchanged
ends. The binary searches use logarithmically many comparisons with
geometrically decreasing lengths. Very long runs may force a long scan
or copy to align a cut. Each individual rank adjustment may shift O(P)
list references. Materializing a new answer takes O(k) work. Releasing
the callable drops its retained state. Callers can keep earlier answers.

Run `python3 -B check.py` with Python 3.10 or later. An independent scanner
checks each entire tuple, its types and ties, including after other calls.
Tests cover interleaved streams, arbitrary bytes, random splices, very
long runs, both extremes of k, and changes to both ends.

| Example | Snapshots | Local updates | Reused cut pairs | Bytes tokenized | Full scan bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short field | 6 | 5 | 4 | 459 | 1166 |
| Moving edits | 41 | 36 | 1 | 8838 | 27949 |
| Splitting and joining | 17 | 15 | 14 | 1087 | 10414 |
| Both ends changed | 24 | 0 | 0 | 37632 | 37632 |

These counts include the first document and both sides of local
recounts. The last column sums all document lengths for one stream
scanned in full on every call. The counts omit comparisons, allocation,
lookup and ranking work and do not establish runtime gains. With edits
at both ends the method may rediscover nothing despite an unchanged
interior. Short inputs, many affected ranks or rapidly moving edits
can make direct full extraction cheaper.
