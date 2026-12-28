# Reusing token counts across shifted document edits

Call `make(vocabulary, k)` once per stream and pass each complete bytes document to the returned function. The vocabulary is a tuple of distinct ASCII identifiers, with letters or underscores first and digits also allowed thereafter. Its order gives permanent IDs starting at zero. The function returns an immutable tuple of the first k IDs by decreasing count, breaking ties by increasing ID and including zeros. Inputs are assumed valid, with k between one and the vocabulary size.

Suppose an editor changes a heading and rewrites the last paragraph. A longer heading moves every token in the middle. A comparison at fixed offsets could miss almost all of the shared text. Here an exact interior match lets the middle keep its contribution to the counts even if both ends have changed. This can also help when comparing successive generated reports or complete source buffers.

## Finding text to keep

Each call translates all bytes outside ASCII letters, digits and underscore to spaces. Splitting on whitespace now gives maximal runs, preserving case. A run such as `9foo` stays whole and cannot match a vocabulary entry. Two equal translated documents give the same answer even when their original punctuation differs.

Starting from both ends, the algorithm compares adjacent slices in powers of two down to 64 bytes. It trims the equal prefix to end after a space and the equal suffix to begin with a space. The suffix cannot overlap the prefix.

For a remaining pair of spans each at least 1024 bytes long, the algorithm samples a 64-byte slice near the old midpoint, then tries the quarter points if needed. It checks the corresponding positions relative to either end of the new span, then searches inside that span with `bytes.find` if both checks fail. It extends each match in both directions using exact comparisons. A retained interior must begin and end with spaces and cover at least 256 bytes. Searching on either side to a depth of three allows up to seven such matches.

Each accepted pair contains identical complete runs. No run crosses a cut, even if a digit or a newly removed separator changes the interpretation of a very long identifier. Matching any one of several equal copies is safe because subsequent searches exclude the retained bytes in both documents. Joining the remaining gaps with spaces prevents new runs forming across gaps. The difference between the two gap histograms is therefore the exact change to the whole histogram.

## Updating the ranking

For vocabulary size V, let S be the smallest power of two at least V. Store a positive count as the integer ID minus S times that count. These keys are negative, sort in the requested order, and retain the ID in their low bits. Python integers accommodate growing counts. Missing IDs have count zero.

For at most 32 changed vocabulary counts, binary search locates each removal and insertion in the sorted list. If no operation touches the first k positions, the previous reply remains valid. Larger batches rebuild the sorted list. With fewer than k positive IDs, scanning the first k IDs supplies enough missing IDs to fill the reply. A new tuple leaves earlier replies intact.

## Costs and limits

Setup builds the vocabulary lookup and the empty reply. The first nonempty document needs a full count. Each later call still translates the complete input. For unequal versions the function recounts the new one if either length is below 512 bytes, the length difference exceeds half the new length, or the total old and new gaps exceed half the new length. These thresholds are heuristics. Discovery may already have done several passes before falling back.

Shared regions can avoid allocating and counting many short tokens. Scattered changes, repetitive anchors, sparse separators and unrelated inputs can waste search work. Translation, slice copies and searches can dominate documents with few tokens. For P positive IDs a list edit can move O(P) references. A rebuild sorts in O(P log P) comparisons. A refreshed answer takes O(k) work. These costs can outweigh the avoided counting.

The stream keeps the vocabulary index, one translated snapshot, the positive scores and their sorted keys, and one reply. Temporary space can grow linearly with the combined document sizes for slices, runs and histograms. Callers retaining old replies own that additional storage.

## Checks

Run `python3 -B check.py`. An independent regular expression scan, digit filter and full sort check complete ordered answers. Cases include small exhaustive strings, shifted interiors, arbitrary bytes, joined and split runs, repeated anchors, unrelated versions, interleaved vocabularies and saved replies. These checks address correctness and give no elapsed-time estimate.
