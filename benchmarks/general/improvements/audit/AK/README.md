# One more stroke can trigger a full range index

The paint reducer scans backward because an assigned pixel ignores every earlier write. It first gives each interval a small scan allowance. If one interval runs out before covering the strip, the entire batch can fall back to an index. The sum of the useful scans can still be very small.

## A queue with uneven coverage

Use m requests over m² strokes, with m equal to 32 or 64. The first m² − m strokes write small patches in the low half of the strip. The last m alternate between writing the entire low and high halves. No single stroke covers the strip.

The m − 1 long previews are the intervals from i to m² − i exclusive for i from 0 through m − 2. Each ends in two complementary writes. The remaining preview starts at zero and initially covers m + 1 strokes. Extend it by one repeated stroke. Repeating that assignment changes no pixel and adds no covered bit. The longer interval has exactly the same reply. The queue covers the entire source and all intervals are distinct.

The allowance is 1 + floor(m² / m), exactly the original short length. The extra stroke exhausts it. The common cut shortcut is unavailable because m² exceeds 16m. Endpoints include zero and one, so the fallback chooses tiles of length m.

With the short preview first, the initial full-mask test reads one row. Its failed tail probe reads m + 1. The first m − 1 tiles read m rows each, and the last tile reads two. Partial edges add two reads for the short preview and two each for the m − 2 long previews with unaligned ends. The right edge already covers every pixel, so the left edge is skipped. The total is (m + 1)² + 1. Moving the short preview to the end wastes another 2(m − 1) probes.

| Requests | Original length | Extended first | Extended last | Pooled after extension |
|---:|---:|---:|---:|---:|
| 32 | 96 | 1,090 | 1,152 | 96 |
| 64 | 192 | 4,226 | 4,352 | 192 |

The middle three columns count source row reads derived from the reviewed branches. The last column counts reads in the demonstration. Neither measure includes index joins, endpoint checks, storage, allocation or release.

## Share the allowance

The audit includes a wrapper that spends at most one source width on reverse scans across the whole queue. A pixel's first backward write is final. If the interval ends first, the still untouched pixels are transparent. Both outcomes certify a complete reply. When the budget runs out, keep completed replies and send the unfinished request and remaining suffix to the original evaluator.

On the extended queue this takes m + 2 reads for the short preview and two for every other preview, or 3m in either order. With persistent partial coverage the wrapper can waste a full pass before indexing. A similar tradeoff arises when reconstructing document formatting from assignments. A few fields with long histories can coexist with many previews settled by recent style resets.

## Empty intervals can change the chosen algorithm

For jobs, request m windows of length m starting at 0 through m − 1 over m² rows. Their shared cut requires 2m − 1 row visits. Insert an empty request at the far end. Its only reply is None, yet it expands the apparent width to m², equal to the total requested length. The evaluator now scans m² positions directly. At m = 64 that changes the count from 127 to 4,096. Reserve empty reply slots before computing the width, cut and alignment, then scatter the nonempty answers back in order.

## Verification

Run `python3 -B audit.py trial.py improved.py` using the reviewed files. A separate reference uses signed audio extrema and squared energy, release bounds from job suffix durations, and forward masked writes. It checks every interval on small sequences through length four, then exercises overlapping tables, clipped tiles, common boundaries, large integers and the two adversarial families.

Both submitted methods matched all 19,355 replies across 840 payloads, including exact types, duplicates and ordering. The wrapper matched on every paint case. All saved replies were checked again after later calls. These bounded tests establish no runtime comparison or general proof of correctness.
