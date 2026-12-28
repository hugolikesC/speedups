# Reusing word counts across shifted byte fragments

Call `make(vocabulary, k)` once per stream, then pass each complete bytes snapshot to the returned function. A vocabulary is a tuple of distinct ASCII identifiers with letters, underscores and optional digits after the first byte. The output is a tuple of the first k zero-based IDs by decreasing frequency, breaking ties by ID. The caller may keep any earlier tuple. Each stream processes one request at a time.

## Finding reusable text

A paste near the top of a file moves every following word. For example, pasting 300 bytes and later deleting 20 moves a region by 300 bytes and the tail by 280. The matcher walks the previous fragments in document order. It tests the last observed displacement, then the total length change, then searches within 1,024 bytes on either side of its first prediction. Every acceptance requires an exact byte match entirely after the text already covered. The next prediction advances from the end of that match by the sizes of any skipped fragments.

A gap gets fresh fragments of about 1,024 bytes. The last fragment can absorb a remainder up to 256 bytes. Reuse requires at least 256 bytes, so even a long sequence of one-byte edits cannot accumulate tiny stored fragments indefinitely. There is at most one short fragment in each gap between retained pieces, plus possible end gaps. Duplicate text can lead to a different alignment from the original edit. All alignments give exact coverage because every uncovered byte goes through the gap parser.

## Counting across boundaries

Each fragment stores its bytes, the positions of its first and last separators, and an immutable tuple of vocabulary IDs with repetitions for the runs enclosed by separators. A byte translation maps every separator, including bytes above 127, to a space. Splitting preserves entire digit-leading runs, which cannot equal any vocabulary entry. All dictionary lookups use exact case-sensitive bytes.

Only runs touching fragment edges need fresh context. In a second pass, keep the document offset immediately after the previous fragment's last separator, initially zero. The next fragment containing a separator closes the pending run at its first separator. Advance the pending start to just after its last separator. Fragments without separators simply extend the pending run. The document end closes the final run. For example, adjacent edges ending in `9fo` and starting with `o ` produce the discarded run `9foo`. Inserting a space after the digit lets `foo` count.

This partitions all nonempty runs into enclosed runs and edge runs exactly once. Each eligible edge run uses a single slice from the current document, even across thousands of fragments. A run longer than the longest vocabulary entry needs no slice.

## Updating the ranking

If more than half the old bytes survive in matched fragments, subtract discarded IDs and add new IDs, including changes in the two edge lists. Otherwise recount all current IDs. Equal snapshots immediately reuse the previous reply. A shrink to half the previous size or less skips matching.

Internally, one-based IDs fit in a fixed number of low bits. Subtracting the count shifted left by that width gives a negative integer for each positive count. Sorting these integers gives the required order and masking recovers the ID. Counts use Python integers. Up to 32 changed counts use binary searches and list edits. Larger changes trigger a fresh sort. If the old top k were all positive and every edited key stays strictly behind the old cutoff, that prefix is unchanged. When positive entries run out, scanning the first k IDs supplies enough missing IDs in ascending order.

## Costs and limits

The first call on nonempty input pays for all text extraction and sorting. Setup builds a vocabulary index, byte table and initial zero-count reply. Local edits in token-rich files can reuse most interior IDs. Byte comparison still scans unchanged text, and every changed version visits its fragment boundaries. Opposing shifts beyond the search window, dense edits, repeated near matches and short documents may leave little to reuse. Searching and then rebuilding can cost more than a direct full scan. A sparse list edit can move every positive ID. Sorting p positive IDs costs O(p log p), and materializing a new answer costs O(k).

Only the latest document, fragments, edge IDs, scores, order and answer survive between calls alongside the vocabulary index. Raw fragment slices can duplicate the document in memory. ID tuples can be large for frequent short words. A transition can temporarily hold both versions and their summaries. Dropping the callable releases its stream state. No performance claim follows from these bounds.

Run `python3 -B check.py` to compare full immutable replies against a separate regular expression scan, count and full sort.
