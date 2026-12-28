# Reusing immutable batch results by position

An export script compresses one file, then exports it again with a six-byte index. The script checks that the first file is unchanged and reuses its compressed bytes. The second position is new, so the script compresses the index. Each file is compressed independently. If compression depends on earlier files, their effect on the compressor must be part of the input.

## How to reuse a batch

The first call transforms every item and saves four references in a tuple. These point to the function, a version, the input tuple and the ordered output tuple. No lookup table is built. The next call can use this snapshot in the same process.

Check that the function is the same object and the version bytes are equal. A mismatch means rebuilding everything. If both checks pass and the input tuple is the same object, return the snapshot. For a new tuple, try the same position in the old batch for each item. A sort that already computed a permutation can supply the old positions as integer hints.

Reuse the saved output only if the position is in range and the old input is the same object or equal byte for byte. Otherwise run the function on the new input. Processing the new sequence in order preserves duplicates and handles insertions and deletions. A wrong hint can miss a match without changing the answer.

## Why the check is sufficient

The function must be pure and deterministic. Use plain built-in tuples of immutable byte strings for inputs and outputs, and a byte string for the version. Include any context specific to each item in its input, even its position if that matters. The version must cover all shared settings and dependencies. Change it if the code changes in place. Under these conditions, a hit supplies the same output value as a fresh call. Callers must accept shared objects and pass the saved snapshot back unchanged.

## What the demonstration counted

In `experiment.py`, direct execution of the two exports above uses three compressor calls on 2,236 input bytes. With position checks, the compressor receives 1,121 bytes in two calls. Both totals include the first export of the 1,115-byte file. Reuse costs two snapshots, one version check and two position probes.

A second example exports four files four times. The initial build is followed by a sort, one edit and a change of compression level. Direct execution makes 16 calls. Checking only the same positions makes 13. Using the sort order makes nine, split across the exports as four, zero, one and four. Indexing the preceding batch in a dictionary also gives nine calls. It takes eight insertions and eight lookups where the position method uses eight probes. These operations have different costs. All methods returned the same ordered bytes on every example.

In two other exports, the sort order is unavailable. The position check leaves all eight direct calls in place. The dictionary needs four.

An input check can also add work. Three jobs each read the first byte of an 8,192-byte buffer. Only the last byte changes. Two comparisons can inspect 16,384 byte positions and save no calls. Checking identity alone avoids scanning, at the cost of missing equal copies.

## Where to try it

Stable positions also occur when a report groups balances by account or a renderer processes image tiles. Budget for version comparisons, a new tuple of output references on a changed batch and keeping both snapshots alive during a refresh. Release the previous snapshot afterwards.

The programs in `trial.py` check blocks of 32 fixed-width records at matching or shifted positions. A separate record cache for each setting handles misses. The three applications update departure signs after delays, recalculate shipment weights as cartons enter or leave a manifest and adjust signal envelopes after sample edits or a change of zero point. The adverse case shuffles repeated cartons behind a fixed dispatch list. Its first block still passes the layout check.
