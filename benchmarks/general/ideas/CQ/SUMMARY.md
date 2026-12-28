# Caching results for byte ranges before slicing

A renderer wraps six standard paragraphs and one new note in each report. A cache keyed by paragraph text can reuse a line count even if the paragraph moves. Each lookup still requires a slice of the document. If the renderer knows the boundaries, it can check for reuse before making that copy.

## Establishing an exact match

The wrapper in `experiment.py` takes an immutable byte buffer and a sequence of valid half-open ranges. It returns one result per range in order, including duplicates. A new token identifies every batch. A cache entry holds the exact bytes, the result and a hint giving the token and starting offset of the last confirmed occurrence.

For each probe, the wrapper reads two eight-byte words near the one-third and two-thirds marks. These words and the range length form a lookup key. Different paragraphs can share a key. Matching tokens, offsets and lengths identify the same bytes because the buffer cannot change. In every other case, the wrapper checks the stored bytes against the range in place. Only an exact match permits reuse. A collision can waste work or displace an entry without changing the answer.

The function must have no side effects and always return a bounded, immutable result determined by the bytes alone. Callers must accept shared results and use the wrapper sequentially without reentry. A change in layout width requires a fresh cache. The caller still has to find the boundaries.

## Paying for reuse

Two ordered dictionaries start empty and hold up to 31 entries each. On a miss, the wrapper slices the range, calls the function and stores the slice and result in a first-in, first-out queue. A hit in the queue promotes the entry to a protected cache that evicts the least recently used item. One-off requests can evict queued entries while leaving protected entries intact.

Each probe reads 16 bytes and hashes a small key. It can require two dictionary lookups and two full comparisons. Hits update position or recency information. After a miss involving a rejected candidate, future probes shift both sample positions, cycling through offsets of zero, eight and sixteen bytes. The cache tracks 64 shifts indexed by length modulo 64. Sharing shifts can hide earlier entries even for unrelated lengths.

Ranges shorter than 64 bytes or longer than 8,192 bytes bypass the cache. After 16 consecutive probe misses, probing pauses for 64 eligible ranges. The cache retains at most 507,904 argument bytes plus results and metadata.

## What the checks showed

The synthetic renderer processed 168 paragraphs in 24 documents. A direct loop wrapped all 168. Both the wrapper and a 62-entry cache keyed by sliced text wrapped 30. The text cache required slices totaling 77,092 bytes. The wrapper sliced 15,429 bytes and compared 61,663 bytes on 138 hits. These logical byte counts describe this input only.

For 240 signal energy requests over 12 positions, both the wrapper and a cache keyed by range endpoints needed 12 calculations. Across 320 kit mass calculations, the wrapper made 265 JSON parsing calls with shifting samples and 288 with fixed samples. Peak retained argument bytes rose from 5,344 to 17,854. This example informed the shift policy.

Four ranges differing only in the last byte defeated every sample position. The wrapper made 241 calls in 242 requests versus four for the cache keyed by full slices. A pause can also miss a burst of repeats. Reuse pays only when the avoided calls and slices cover discovery, verification and maintenance.

## Applying the idea to snapshots

In `trial.py`, XOR locates the first and last changes in equal-length snapshots. The program reuses output outside that span. It converts edited palettes to grayscale, computes stock replenishment and formats departure times. A full palette crossfade tests widespread changes. Each record must be independent, with fixed input and output widths. Even two distant edits can force a full rebuild.
