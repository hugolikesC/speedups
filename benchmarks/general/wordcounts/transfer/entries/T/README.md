# Updating word rankings from complete byte snapshots

Use `rank = make(vocabulary, k)` for a fixed tuple of distinct ASCII identifiers and call `rank(document)` on each complete byte string. Each answer is a tuple of the first k vocabulary positions by descending count and then ascending position. The evaluator needs no edit offsets. It keeps the current document, a ranking and small immutable summaries of recently edited fragments.

## Finding edits

The first nonempty version is counted in full. On a change, exact byte comparisons locate shared ends. The searches compare slices of a memory view against the new bytes with `startswith`, leaving up to 64 uncertain bytes at each end of the changed region. Matching from the right accounts for insertions and deletions. For a broad change between equal-length versions, the evaluator bisects the middle and skips equal subranges. After 16 unequal leaves it can fall back to a single region.

Each saved fragment has two pairs of boundaries. The inner pair defines where the text may change. The outer pair includes any adjacent word runs needed to count the change. Boundaries are distances from the two ends of the document. One fragment can grow or shrink. With several fragments, the evaluator requires the same document length and verifies every gap. A failed check triggers fresh discovery. A successful check lets it reuse the previous fragment counts and skip unchanged fragments.

## Why the local counts suffice

A bytes regular expression extracts maximal runs of ASCII letters, digits and underscores. Looking up the entire run in the vocabulary rejects every digit-leading run, including one like `9foo`. Non-ASCII bytes separate runs.

Let L be the longest vocabulary entry. Extend each edit through the neighboring runs on both sides, stopping at a separator, a document edge or L + 1 word bytes. A run clipped at this last limit is already too long to match, even if its visible part begins with a letter. A shorter neighboring run is present in full. Thus deleting a separator, inserting one inside a word or changing the first byte of a run all give exact local differences.

Separated edits are merged if the unchanged gap has fewer than L + 1 bytes. Otherwise any shared context belongs to an unchanged gap and neither edit reaches the other. The edits can be applied one at a time with the same local differences. Subtracting old counts and adding new counts across fragments therefore updates the whole document exactly.

## Ranking and costs

For vocabulary size V, the integer key `i - count * V` puts larger counts first and breaks ties by increasing ID. Positive counts have negative keys. The sorted list contains only those keys, and the remainder modulo V recovers the ID. If fewer than k IDs occur, enough absent IDs exist among the first k vocabulary entries to fill the answer in order.

A few score changes use binary search and list shifts. More than 32 changes trigger a fresh sort of active keys. If every changed key lies beyond the previous cutoff both before and after the update, the existing answer still applies. Publishing a replacement costs O(k) and leaves saved tuples untouched.

Setup builds the vocabulary index and finds the longest entry in two passes. Full extraction creates a list of runs and a frequency table, then sorts the positive keys. Between versions, the evaluator retains at most 16 summaries of regions up to 512 bytes each. Discovery can still read the entire input and repeat comparisons. The benefit depends on avoiding enough tokenization, allocation and ranking work to pay for those reads. A list insertion or removal can move every active key. Long vocabulary entries can enlarge the context. Small snapshots, large size changes and newly discovered regions whose combined old and new scan lengths reach the new document length use full extraction. Widely scattered changes or several shifts can incur both discovery and rebuilding costs.

## Checks

Run `python3 -B check.py` in this directory. A separate byte-by-byte scanner and full sort check all returned IDs, ties and counts. Tests include interleaved evaluators, old replies, both extreme values of k, arbitrary bytes, distant changes, long runs and unrelated versions.

In the local editing example, deleting the space in `f oo` changes an 8,197-byte snapshot to 8,196 bytes. The evaluator compares 4,064 bytes at the front and 4,099 at the back. The old 36-byte fragment already has a summary. The new regular expression scan covers 35 bytes, replacing one occurrence each of `f` and `oo` with one `foo`. A direct full scan would tokenize all 8,196 bytes. These byte counts measure only part of the work.
