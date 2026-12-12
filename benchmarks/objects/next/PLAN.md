# Can faster string handling help ordinary record output?

The [first comparison](../RESULTS.md) found a small overall improvement over direct orjson on 22 application streams. The [repeat](../repeat/RESULTS.md) showed how much that result depends on object history. Some of the largest losses came from records with long text. Test three changes to [writer A](../A/README.md), which shipped in 0.16, and compare them with [B](../B/README.md), which reuses fragments. Keep the earlier [flat dictionary contract](../PLAN.md). Each call must produce the complete compact object as UTF-8 bytes in insertion order. Inputs, key order and scalar types may change freely. Rejections must leave the writer usable.

## Designs

- [Reuse](../reuse/README.md) keeps at most 64 KiB of scratch between calls and can copy up to 64 long unescaped prefixes directly from their source into the reply.
- [Strings](../strings/README.md) scans groups of 32 bytes, uses a table for escaping and converts short non-ASCII strings directly.
- [Joint](../joint/README.md) combines both. An early escape can still defeat direct copying. Retained scratch can contain old data.

## Selection and transfer

Use all 37 known streams from the [earlier study](../README.md) for development. Include the 12 original development streams, 22 applications and three project exports. Give each stream its complete median time in nanoseconds and sum those times per method. Choose the checked method with the lowest total among A, B, Reuse, Strings and Joint, breaking ties in favor of A then alphabetically. A validation failure disqualifies the method. Freeze the code, then publish the development evidence and the decision before inspecting the separate document generator. Report any failure on new cases without picking a replacement.

The transfer group uses flat records made from historical public project documents by a separate author. The documents themselves were already public. The export design and generator remain unopened by the selector until the choice is published. The primary comparison is the ratio of the sum of per-stream medians for direct orjson to that for the selection on these exports. Also report A, B, every other candidate, the standard library and UltraJSON, including all losses. Report a separate synthetic diagnostic varying text length, escapes, alphabets and record width. Keep that deliberately targeted stress test out of the selection and the transfer totals.

## Measurement

Use [the same direct calls, configured encoders and byte checks](../trial.py) with orjson 3.13.0 and UltraJSON 5.13.0. Require all output bytes and input fingerprints to match. Exclude an incompatible library only from the affected stream and use matched streams for ratios. Measure on GIL-enabled CPython 3.13 on one macOS arm64 host with PYTHONHASHSEED=280173. Build and load the extensions before timing, reporting those costs separately. For each stream include binding a fresh writer, creating every reply and releasing the writer. Keep every reply alive until the clock stops. The dictionaries can be warm. Exclude data preparation, parsing and validation of results. Use one unscored pass followed by eight [balanced rounds](../../sequence_trials.py). Also show the cost through the first reply. Check memory and repeatability separately. A win for this restricted contract cannot establish a universal speedup.
