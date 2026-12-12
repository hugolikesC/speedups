# Same repeat rate, different cost

These three binary batches each have **19 distinct keys per 64 positions**. Exact dictionary reuse can skip 70.3125% of the calls in every batch. The difference is how much work each skipped call saves and how much of the input must be hashed to recognize it.

| Name | Positions | Distinct keys | Operation and key |
|---|---:|---:|---|
| `l-wave-info` | 512 | 152 | Inspect a PCM clip using the complete WAVE bytes as the key. |
| `l-packbits` | 192 | 57 | Decode an image strip using its edition and artwork number as the key. |
| `l-page-inflate` | 128 | 38 | Inflate an archive page using its complete compressed bytes as the key. |

* **Audio** — Four scenes each contain 120 shared effects and eight exclusive clips. Reading rate, channel count, sample width and frame count touches a fixed part of the header. Hashing a fresh clip can read all 172 to 8,236 bytes. This can make caching slower even with many repeats.
* **Images** — Each sheet uses nine shared strips and three unique ones. Each record is a mutable list with a page, slot, asset identifier and PackBits stream. The identifier is a tuple containing eight edition bytes and an integer. Together they determine every pixel. A cache hit skips decoding all 16 rows of 64 pixels. The page and slot only describe placement.
* **Archives** — Six small directory pages recur across 16 volumes. Each volume also has two unique, larger data pages. The repeated calls account for only 107,520 of 507,904 decompressed bytes. The stream writer specifies the stored block, fixed Huffman codes, zero runs and Adler-32 checksum directly so changing compressor versions cannot change the inputs.

## Run locally

Use Python 3.10+ with the standard library, including zlib.

```sh
python3 -B check.py
python3 -B check.py --time
```

`cases(seed)` yields three tuples containing a name, operation, zero-argument batch factory and optional key projection. Use an integer seed. Each factory makes a fresh list by value, including separate byte objects for repeated payloads. Data is synthetic. The decoders assume these generated formats and valid input.

The checks compare direct execution, dictionary reuse and independent reference answers on three seeds. They also check object identities, output types, repeat counts, mutation and input size. The timing option reports median microseconds per batch over seven alternating trials on the first seed. Every trial uses fresh inputs. Timing includes answer construction and any dictionary setup, excluding generation and checks. The ratio divides direct time by reuse time. Size estimates sum shallow object sizes recursively and may count shared integers more than once.
