# Ranking words by cancelling unchanged blocks

Call `make(vocabulary, k)` once for a stream. Pass the returned function each complete byte snapshot. Its tuple contains the first k vocabulary positions in decreasing frequency order, with ties in increasing position order. Even absent words qualify. The vocabulary is a nonempty tuple of distinct ASCII identifiers and k ranges from one through its length.

## Discovering changes without offsets

A paragraph can move or grow without changing most word counts. Cut at occurrences of the same short byte string in both versions, then cancel equal blocks anywhere in the document. Block lengths can vary. Counting multiplicity lets two identical copies cancel two copies in another position while still recording a third copy as an insertion.

The first snapshot gets a full count. An identical snapshot reuses the last reply. For a change between similarly sized documents of at least 1,024 bytes each, choose a marker from the middle 4 KiB of the previous snapshot, or the entire snapshot if smaller. Try suffixes ending at a separator near several sample positions. Extending a common separator to include preceding bytes can reduce the number of splits on text containing mostly spaces. The density estimate only selects a marker. Each split and each equality test uses the actual bytes. A usable partition stays available for the next change.

For example, with marker `b"o "`, the bytes `b"foo bar foo z"` split into `b"fo"`, `b"bar fo"` and a tail `b"z"`. Each complete piece implicitly includes its terminating `b"o "`. Group complete pieces by exact value using a counter. Cancel equal tails separately. Join surplus pieces on each side with the marker, appending the changed tail or an empty tail. This restores the final marker too. Extract words only from these two residual strings and subtract the old frequencies from the new ones.

## Why this preserves the full result

Every marker ends outside the ASCII letters, digits and underscore. No maximal word run can straddle the cut after it. Thus the token counts of complete blocks and the tail add independently, even if a marker contains part of a word or several words. A separator inserted or removed inside a long run can change the boundaries of several blocks. Equal complete blocks still have equal contributions wherever they appear. Python byte dictionary keys resolve hash collisions by equality.

The bytes pattern `\w+` takes whole ASCII runs. Digit-led runs cannot match an allowed vocabulary entry. Non-ASCII bytes are separators. For V vocabulary entries, the rank key for position i with positive count c is `i - c * V`. These negative integers sort first by descending count, then ascending position. Remainder modulo V recovers the position. Sparse changes use binary search and list updates. Larger changes rebuild the sorted keys. When fewer than k words occur, the first k positions contain enough missing entries to fill the tuple in order. No returned tuple is mutated.

## Costs and limits

Construction indexes the vocabulary. Initial extraction and full rebuilds scan all runs, filter counts and sort the positive keys. Small edits still require splitting, copying, hashing and comparing blocks across the new snapshot. The first attempted comparison also partitions the previous one. Under ordinary dictionary costs this discovery takes linear work in the scanned bytes. It can save most of the token extraction on long documents with a few local changes. Reordering entire blocks may leave no residuals.

With M positive counts and D changed counts, patching can move O(DM) list elements. Patching is limited to 64 changes and at most a quarter of the old positive keys. Rebuilding the order costs O(M log(M + 1)) after updating the counts. Producing a fresh answer costs O(k). Each stream keeps only the vocabulary index, current scores and order, last reply, latest snapshot and at most one partition. Temporary space includes the previous partition, residuals and extracted runs during an update.

Sizes differing by more than a factor of two trigger full extraction. So do sparse or excessive marker matches, a failed marker search, and combined residual lengths above two thirds of the new size. A long identifier in the sample, a change to a common marker, or widespread replacements can defeat reuse. In those cases discovery can add work to a full scan.

## Checks

Run `python3 -B check.py` with Python 3.10 or later. A separate byte scanner and complete sort check each reply, including saved replies across interleaved streams. Tests cover arbitrary bytes, ties, moves, shifts, changed separators, long runs, repeated pieces and unrelated replacements. The reported residual lengths describe bytes passed to token extraction in two examples. They exclude discovery and ranking and do not measure speed.
