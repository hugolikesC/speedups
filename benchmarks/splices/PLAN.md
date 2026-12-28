# Can one editor update an arbitrary summary after insertions and deletions?

In the [original proposal](README.md), a byte string has a summary that can be combined with the summary of an adjacent string in order. The operation is associative, with the summary of the empty string as identity. Neither invertibility nor commutativity is required. A summary may be opaque, immutable and unhashable. The editor can never inspect its contents. A change provides only two current offsets and the replacement bytes. Return the complete summary initially and after every edit. Empty edits, deletion of the entire document and insertion at either end are all legal. Do not assume future edits or a particular character set.

## Controls and selection

Five independently implemented general editors, A, B, D, E and H, compete with three controls. Whole constructs the new byte string and scans it again. Blocks uses a simple flat collection of summary blocks and combines them in order. Control uses a mutable buffer followed by a full scan on development, and hand-written application code on the new streams. Each application can exploit the semantics of its summary. All methods have to return the same stable answers.

Use six known combinations of scan costs and edit patterns with seeds 526391 and 917831. Choose one general editor by the lowest geometric mean time relative to Whole across all twelve streams on CPython 3.13. Use the product of the doubled medians to make the same comparison exactly. Break ties alphabetically. Include the complete run starting with construction. Require a separate correctness audit before selection. Publish the code hashes, development data and choice before opening any of the new workload files. Disclose a failure after that point and keep the original choice.

## Transfer

Eleven contributors each implement one program, a reference scan, an ordered merge and a specialist. Use two new seeds, 842261 and 397753, for each. Task topics were assigned in advance and cover editing, layout, stateful scanning, statistics and bulk imports. The designs and actual inputs are hidden from the method authors and selector through selection. The test includes a deliberate control favoring a full scan. The 22 streams are synthetic with paired seeds. They do not represent independent deployments.

Include at least one insertion, deletion and replacement in each stream of 48 to 128 edits. Check 1,000,000 to 20,000,000 bytes summed over all revisions and at most 512 KiB per revision or inserted chunk. Verify every answer against a complete rescan. Compare exact built-in types and values, including all tuple fields. Check the merge law separately. Count bytes passed to the scan function and calls to merge outside timing. A specialist can bypass both functions.

## Measurement

Run on a single arm64 Mac with GIL-enabled CPython 3.13 and 3.15 and PYTHONHASHSEED=280173. Give each method a fresh instance and no future edits. Include construction, initial response, every edit and response and release. Keep answers live until the clock stops. Input preparation, reference calculations, validation and instrumentation are separate. Use one unscored pass followed by eight [balanced passes](../sequence_trials.py). Report per-stream medians and the geometric mean of paired Whole to selected ratios as the primary transfer comparison. Also report sums of medians, strict wins, every loss and the same comparisons against Blocks and the application specialists. Report setup through the first response separately. Avoid calling a reduction in bytes scanned a time saving.
