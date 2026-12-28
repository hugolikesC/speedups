# Updating range sums from the edges of a moving window

An editor shows 4,096 bytes of a document and counts the line feeds in view. Scroll forward seven bytes and the count may change. A cache keyed by both endpoints misses because the range is new. Yet 4,089 bytes remain in view. Subtract the line feeds in the seven departing bytes and add those in the seven arriving bytes. The update scans 14 bytes in two calls.

## What makes the update exact

Each request identifies a source by its stable nonnegative integer index and gives two valid offsets. The left endpoint is inclusive and the right is exclusive. Sources stay immutable. Requests arrive in order and each answer must equal a fresh scan of that range.

The scan must be deterministic, free of side effects and exactly additive over adjacent ranges, with zero for an empty range. Moving the left endpoint right removes a contribution. Moving it left adds one. The right endpoint follows the opposite rule. Scan forward between the old and new positions of each changed endpoint. The unchanged interior cancels. This works for signed integer totals and for windows that shrink or grow.

Floating-point sums can change when regrouped. Counting a two-byte pattern can also fail because a match may straddle the cut. Changing a source or the scan rule requires invalidating the saved totals.

## Choosing what to keep

The cache in `experiment.py` starts with a fixed number of slots and initializes two identifiers per slot. The first eligible request for a source requires a full scan. An exact repeat can then return the saved total. Each slot holds one total, its endpoints, the resident source index and one competing index. The cache keeps the source collection alive.

The source index modulo the slot count selects a slot. Checking the full index prevents a collision from returning another source's total. On a conflict, the first request records the competing index. A second request for that source replaces the resident unless a different competitor intervenes. Requests for the resident preserve the pending index.

Short ranges bypass lookup. For a changed range on a resident source, add the absolute distances moved by the two endpoints. Use the update only if scanning those edges saves a specified minimum number of items over scanning the whole new range. A second threshold can cover the extra call when both endpoints move. Otherwise scan the new range and replace the saved endpoints and total.

## What the demonstration counted

Each trace began with four empty slots and compared all 64 answers in order with 64 direct scans. The editor trace interleaved four documents. Four initial scans covered 16,384 bytes. The next 60 updates covered 840 more, giving 17,224 bytes against 262,144 for direct scanning. The cache made 124 scan calls, performed 64 probes and wrote 200 slot fields after setup.

For moving sums of audio samples, the scans covered 2,288 samples against 32,768 directly. A growing sales report scanned 316 order lines against 4,576. Only the right endpoint moved in that report, so both methods made 64 calls.

Scan lengths count requested items. Dispatch, arithmetic and memory access have separate costs. With a width of 16 bytes and the same seven-byte shift, allowing any saving reduced the total from 1,024 to 904 bytes but added 60 calls. Each update saves just two bytes to offset a second native call and cache maintenance. Alternating disjoint ranges on one source saved none of the 65,536 bytes scanned directly and still required 64 probes.

## Further applications

The new jobs in `trial.py` sum squared samples while scrubbing recordings, total net cents as a report adds order lines and count line feeds in scrolling text selections. An adverse job requests audio frames at unrelated positions. The implementation can abandon moving sums when distant revisits accumulate. The remaining queries then use direct scans or a cumulative index, whose construction must also be paid for.
