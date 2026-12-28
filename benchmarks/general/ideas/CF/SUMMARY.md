# Caching block results by the identity of a live view

A document viewer counts line breaks on eight visible pages, scans eight other pages for a preview, then returns to the original eight. An eight-entry cache that evicts the least recently used page loses the whole visible set on each scan. How can the viewer keep those counts without copying or hashing page contents on every visit?

## Recognizing a block

If the viewer keeps a stable view of each page, its page number can select a cache slot. The default table has eight slots, so pages 3 and 11 both use slot 3. The cache follows a weak reference there and compares the live object with the incoming view by identity. Only the same object qualifies for a hit. A replacement page with the same number misses, and an expired reference can never match. The cache keys allow the application to release the underlying buffer.

Use a separate cache for each pure operation and fixed set of parameters. Process requests in order without concurrent or recursive calls. Views must support weak references and remain valid, contiguous, one-dimensional views of immutable unsigned bytes. A read-only view into a mutable buffer can still change unnoticed. Results must be small, immutable, and independent of the routing number. They must retain neither the view nor its backing storage.

## Deciding what to keep

Each miss runs the operation once. During warm-up, an empty slot takes its first result. On a collision, the slot remembers only a weak reference to the challenger. If that challenger returns, it replaces the resident unless the resident has protection. A protected resident survives that challenge and loses protection. Either decision clears the challenger. A resident hit restores protection and clears any pending challenge. A new challenger starts over.

Blocks shorter than 64 bytes bypass lookup. Every other call pays for a slot calculation and identity check. After 32 consecutive eligible misses, the cache pauses admission for up to 96 more eligible calls. It still checks residents, and a hit resumes admission immediately. With no hits, only 32 of every complete cycle of 128 eligible misses update the table. This limits maintenance while scanning new pages. It can also delay learning that a new page has become popular.

The table holds at most eight results and sixteen weak references. Reuse pays only when the avoided computations cover table setup, probes, bookkeeping and any cost of creating and keeping stable views.

## What the examples show

The synthetic batches in `experiment.py` supply the same prebuilt views of 1 KiB blocks to every method. Checks compare complete answers in order. In the document example, the viewer makes twelve trips away and back. The identity cache runs the line counter 104 times for 200 requests. Direct evaluation and an eight-entry least recently used cache keyed by content each run it 200 times.

For mean gray levels of image tiles, the identity cache runs 72 computations for 328 requests. Direct evaluation runs 328, and the content cache runs 136. For 400 requests to sum ledger entries across revisions, the identity cache makes 40 calls, direct evaluation 400 and the content cache 16. These counts exclude the cost of deciding when to run the operation.

Equal bytes alone cannot produce an identity hit. On eight blocks repeatedly wrapped in new views, the identity cache computes all 256 answers from scratch. The content cache computes eight. Frequent collisions can also prevent admission indefinitely.

## Reuse after edits

The programs in `trial.py` use stable positions to locate cached summaries. They track the finish time of a dispatch schedule, the longest line across text fragments and the largest drop in tank readings. A replacement changes one block and can affect its ancestors in a binary tree. Repairs stop when the full summary agrees with its old value. A short queue with frequent job changes tests whether maintaining that tree is worthwhile.
