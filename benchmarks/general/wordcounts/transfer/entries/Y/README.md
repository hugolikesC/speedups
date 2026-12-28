# Reusing token counts across shifted records

Create a stream with `query = make(vocabulary, k)`. Pass each complete
`bytes` snapshot to `query`. The vocabulary is a tuple of distinct byte
strings matching `[A-Za-z_][A-Za-z_0-9]*` in full. Tuple positions define
IDs, starting at zero. The result is an immutable tuple of k IDs in order
of descending frequency, with smaller IDs first on ties. Zero counts
participate. The first call extracts the complete document.

## Finding unchanged text

The ranking uses occurrence totals, so it can reuse a record after it
moves. The key is to cut only where a token cannot cross the cut.

First, check for an identical snapshot. Otherwise, compare prefixes and
suffixes by testing byte slices, keeping only verified common lengths.
The search can stop up to 96 bytes short. Trim the shared ends back to
separators. The retained prefix ends with a separator and the retained
suffix starts with one. If a common end has no separator, leave the
entire end in the text to examine. Inserting a space into a long name,
deleting a newline or adding a leading digit can therefore change the
whole affected run.

When both remaining regions have at least 4096 bytes, try to cancel
matching pieces. Three short substring probes check whether splitting
looks worthwhile. A 4096-byte sample of the old region supplies candidate
markers. Each starts with a byte outside the token alphabet. Extend a
frequent separator with following bytes to seek roughly eight occurrences
in the sample. Longer markers also group short repeated rows. The same
marker cuts both versions into pieces of variable size. A split limit
keeps a misleading sample from creating too many tiny pieces.

For example, with marker `b" item"`, the text `b"a item7 item2"` has
head `b"a"` and two pieces whose stored tails are `b"7"` and `b"2"`.
Moving `item2` before `item7` preserves both pieces. Changing `item7`
to `item70` requires removing `b" item7"` and adding `b" item70"`.

The two heads cancel only when equal. A counter of old tails lets each
equal new tail consume one old copy. Rejoin unmatched tails with their
markers, including the marker before the first tail. Every logical
piece after the head thus begins with a separator. Its tokens are
independent of both neighbors, including when the marker contains
letters or digits. Exact byte equality and multiplicity prove cancellation
for every omitted piece. Sampling only chooses where to attempt this.
The difference of the two residual token counts is the difference of
the full counts.

## Updating the ranking

The extractor counts maximal runs of ASCII letters, digits and underscore
with a byte regular expression and `Counter`. A run starting with a digit
cannot be in the vocabulary, so lookup discards the entire run. Other
bytes, including all non-ASCII bytes, act as separators.

For vocabulary size V, a positive count c at ID i has key `i - V*c`.
Ascending keys give the required order, and the remainder modulo V gives
the ID. Python integers accommodate arbitrary counts. Update a sorted
list by binary search for at most 32 changed IDs and sort the active
keys again for larger changes. A change entirely below the previous
top k leaves that reply valid. If there are fewer than k active IDs,
append missing IDs from the first k positions in ascending order.
There must be enough because at most the active count can occur there.

## Costs and limits

Construction indexes the vocabulary. The stream retains one snapshot,
the active ranking, its latest answer and the vocabulary index. Releasing
the callable releases that state. Callers can keep any previous tuple.
Temporary pieces, byte slices and extraction results may occupy space
linear in the combined input sizes. Even when little text reaches the
extractor, discovery can compare, copy and hash much of both versions.
List insertion or deletion can shift the entire active ranking, sorting
A active keys costs O(A log A), and materializing a reply costs O(k).

A shorter input below 512 bytes triggers a full extraction on change.
So does a residual pair totaling at least three quarters of the new
length. Wholesale edits, sparse separators, a poorly distributed marker
and large changes to a single run can all waste discovery work before
this fallback. Moving intact records or making localized edits offers
more opportunity for reuse.

## Checks

Run `python3 -B check.py`. An independent byte loop counts every valid
run and sorts all vocabulary IDs for each answer. Checks include saved
tuples, interleaved streams, extreme k, arbitrary bytes, long names,
duplicate pieces, shift boundaries and a separate multiset identity
for the residuals.

These observations include the first snapshot. The full column sums
snapshot lengths. The extraction column counts bytes sent to the regular
expression, including both old and new residuals. Each row describes one
stream regardless of how many values of k were checked.

| Input sequence | Snapshots | Full bytes | Extraction bytes | Full extractions |
| --- | ---: | ---: | ---: | ---: |
| Shifted records | 12 | 559730 | 90520 | 1 |
| Scattered edits | 49 | 421058 | 128031 | 7 |
| Repeated rows | 13 | 159702 | 34668 | 1 |
| Hostile replacements | 14 | 130785 | 115070 | 12 |

These counts exclude discovery, allocation and ranking costs. They do
not establish an elapsed-time improvement.
