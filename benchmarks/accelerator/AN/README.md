# Storage requests for a local source index

An editor plans how many 1 KiB blocks each file index needs when a group of source units is rebuilt. A unit submits its headers in include order, then its own source. Different units can request the same header. The planner must return one integer for every occurrence so each unit can associate the estimates with its own list.

The reports are synthetic. Each request is a nonnegative integer containing a snapshot of file metadata. There are no external fields to update.

| Bits, counting from zero | Value |
| --- | --- |
| 0–15 | Number of line breaks |
| 16–31 | Number of symbol records |
| 32–62 | File size in bytes |

The index has a 32-byte header. Its line table stores one offset per logical line plus the end offset, giving two more offsets than line breaks. A symbol record stores eight bytes of fixed fields and two offsets. Offsets occupy two bytes if the end position fits in 16 bits and four otherwise. The first stage returns the exact byte count. The second rounds up to whole blocks for that file.

## Two request patterns

In an incremental build, 24 source units rotate through the queue. Each has a common chain of 32 headers, an optional group of one to three additional headers, a private header and the source itself. A small edit affects a shared header or the next source unit between frames. The common requests recur at intervals of 34 to 37 positions.

A bulk import visits unrelated packages. Only two runtime headers recur systematically. Each unit also supplies 25 to 37 new header records and a source record. Both streams have 28 frames with five or six units per frame.

| Seed | Stream | Requests | Distinct metadata | Distinct byte counts | Distinct block counts |
| --- | --- | --- | --- | --- | --- |
| 1 | Incremental | 5515 | 108 | 103 | 26 |
| 1 | Import | 5106 | 4802 | 2815 | 64 |
| 2 | Incremental | 5293 | 108 | 105 | 27 |
| 2 | Import | 5053 | 4755 | 2835 | 65 |

## Computing the answers

Let L be the line break count and S the symbol count. For two-byte offsets the index occupies `2 × (18 + L + 6S)` bytes. A block holds 512 such units, so the result is `(529 + L + 6S) // 512`. For four-byte offsets the size is `4 × (10 + L + 4S)` and the result is `(265 + L + 4S) // 256`. The constants incorporate the upward rounding. With the file size in the high bits, comparing the whole descriptor to 2⁴⁸ selects the correct formula. The boundary includes a 65,535-byte file in the smaller format.

The specialist caches this combined answer by the full descriptor within one call. It maps each frame in order. After two consecutive cached frames with at least three misses per four requests, it clears the cache and computes the next four frames directly. It then tries caching again. A separate size limit clears the cache at a frame boundary once it reaches 4096 entries. With at most 2048 items per frame it can temporarily hold up to 6143 entries.

A general runtime can apply the same cache policy around a composition of pure functions. The key must determine the complete result, including any relevant external state. The difference between consecutive miss counters gives feedback without a separate scan for repetition. A bypass or eviction changes only how often the function runs. Exact keys miss reuse when a size change preserves the offset width, and a switch back to repeated requests during bypass can go unnoticed for four frames. The runtime must still produce every output position.

## Checks

Run `python3 -B check.py` with Python 3.10 or later. The checks compare all ordered replies with fresh evaluation of both stages and decode the metadata independently as bytes. Hand-calculated examples include empty files, exact block boundaries, the offset width transition and maximum field values. A separate sequence switches between distinct and repeated inputs, with changing frame lengths. Saved replies are checked again after subsequent calls.
