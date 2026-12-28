# Delaying cache key copies until a byte range looks reusable

How much stock does a warehouse need at opening? In a 128-byte record, subtracting 128 from each byte gives changes of −7, +4 and −3 units, then zeros. The lowest running balance is −7, so seven units suffice. A refresh can move the record and assign a new row number without changing the answer.

A cache can copy and hash each requested range as a key. Even records seen once incur that cost. A small admission table lets the cache sample first, copy the full key when the sample recurs, and check every byte before returning a saved result.

## What qualifies for reuse

Each cache serves one deterministic function with fixed settings. Calls are sequential. The function has no observable side effects and returns a signed 64-bit integer determined by the selected bytes alone. The caller supplies an immutable buffer and valid ranges in request order. The cache preserves that order and all request identifiers, including duplicates. Finding active ranges in a larger collection would cost extra.

This also covers the widest line of text with eight-column tab stops and the sum of absolute differences between adjacent grayscale pixels. A new starting column or a pixel outside the range would introduce another input. Such context must be fixed or included in the key.

## Admission and verification

For lengths from 32 through 256 bytes, combine the length and four evenly spaced byte samples into an integer tag. The inventory record uses offsets 16, 48, 80 and 112, counting from zero. Ranges outside the size limits bypass the cache. On each miss, evaluate the range in place. A weighted sum of the length and samples selects one of 128 slots. An empty slot or one holding a different tag takes the new tag.

If that slot already holds the same tag, clear it and store a copy of the current bytes with the freshly computed result. Evict the least recently used entry if all 16 are occupied. Starting with an empty cache, three requests for the same eligible record yield one hit.

In the cache, a matching tag locates a candidate of equal length. Compare the full range with the saved key. On success, promote the entry to most recently used and return the result. A mismatch removes the entry and blocks admission for the next eight ordinary misses in that slot. Collisions can waste work or prevent admission without changing any answer.

## What the checks showed

The mixed workload in `experiment.py` gave each application 64 buffers of 4,096 records, each 128 bytes long. Requests for eight recurring and 24 new rows arrived in shuffled order per buffer. The recurring set changed halfway through. At this width, the 16 saved keys and 1,024 bytes of admission slots occupy the same 3,072 payload bytes as 24 full keys. Tags, results and object overhead are extra.

For each application, direct evaluation made 2,048 calls for 2,048 requests. A 24-entry least recently used cache made 1,901 calls and copied 262,144 key bytes. Delayed admission made 1,571 calls and copied 2,048 key bytes. All three methods returned identical ordered answers. The work saved by avoiding 477 calls must cover setup, 8,192 sample reads, 2,048 integer lookups, 477 comparisons and promotions, 1,571 slot updates and 16 insertions.

These counts depend on the request pattern. In a separate test, each of 1,024 distinct grayscale rows appeared twice in succession. Delayed admission made all 2,048 calls. The full-key cache made 1,024. After 128 consecutive misses, the next 384 eligible requests run uncached. A burst of repeats can pass unnoticed during that pause.

## Partial overlap

The programs in `trial.py` ask for opening stock across order periods, text widths with pair kerning and the largest temperature rise around sensor events. They explore reuse within a fixed batch by grouping overlapping ranges and combining partial answers in order. The adverse case uses disjoint inventory periods, leaving no shared bytes to reuse.
