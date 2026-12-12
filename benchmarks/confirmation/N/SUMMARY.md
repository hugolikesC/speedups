# Similar repeat rates, opposite results

Repeated keys accounted for 64.4 percent of thumbnail requests and 64.6 percent of palette requests. Reusing earlier answers in a dictionary made palette lookup 2.27 times as fast. For thumbnails, the same strategy took 15.28 times as long as computing every answer directly.

The difference comes from the work needed to recognize a repeat. A pixel has three small numbers, and finding its nearest ink requires twelve distance calculations. A thumbnail has thousands of bytes, and reading its dimensions requires only the first few.

## Measured costs

The table gives median milliseconds per batch for seed 0 on CPython 3.15.3. Direct execution calls the operation once per row. Dictionary reuse calls it once per distinct key. Both methods return an ordered list of answers.

| Batch | Rows | Keys | Direct ms | Reuse ms | Input creation ms |
|---|---:|---:|---:|---:|---:|
| Cue times | 4,096 | 4,096 | 1.088 | 1.435 | 2.678 |
| Thumbnails | 1,280 | 456 | 0.249 | 3.800 | 2.126 |
| Captions | 6,144 | 2,036 | 1.264 | 1.246 | 1.733 |
| Palette | 1,152 | 408 | 1.211 | 0.534 | 0.089 |

The timing ranges were separate in both examples. The fastest reuse call for thumbnails took 3.750 ms, while the slowest direct call took 0.272 ms. For the palette, even the slowest reuse call at 0.535 ms beat the fastest direct call at 1.208 ms.

## Where the time goes

**Cue times.** At 25 frames per second, advancing by 15 to 100 frames moves the next subtitle start forward by 600 to 4,000 milliseconds. Every timestamp is distinct and converts to a different integer. A dictionary adds a lookup and an insertion for each row without avoiding any parsing.

**Thumbnails.** The edit list combines recurring calibration slates and individual frames. The 1,280 buffers contain 11,685,735 bytes in total. Reading the dimensions means locating a newline and parsing two decimal numbers. Using the complete image as a key requires hashing the bytes of each fresh buffer. Even an exact repeat needs that first hash. Only three output sizes occur, but two images with the same dimensions can have different pixels.

**Captions.** Each mutable record contains a track number, two frame positions, the text and a column limit. Only the final two fields affect layout. Using that pair as the key avoids 4,108 calls. The operation itself is short enough that computing the key and looking up a result nearly offset those savings. The timing ranges overlapped.

If a caption needs two lines, a break removes one space. The total number of unused columns is then fixed. The sum of squared unused widths is smallest when the lines are closest in length. Only the nearest space on either side of center needs consideration. The checker tries every legal break independently. Thirty records could not fit. A missing layout is a valid answer, so the dictionary distinguishes a stored `None` from a missing key.

**Palette.** A preview combines a field of smoothly changing colors with solid bars and a flat background. The search compares each pixel with all twelve inks using the sum of squared channel differences. Equal distances choose the first ink. Here 744 repeated colors avoided 8,928 distance calculations. This rule measures distance in encoded RGB.

## Reproduce

```sh
python3 -B check.py --seed 0 --measure
```

Each measured call gets freshly generated input, including new objects for repeated values. After a discarded pair of calls, nine rounds alternate which method runs first. Input creation is timed separately over the 18 batches per case. The reuse measurement includes projection, hashing, dictionary construction and release, and output construction. Validation is outside the timed region.

These are measurements of two fixed baselines on generated data. Costs can change with interpreter version, key representation, repetition pattern and the amount of work done on a miss. The [raw observations](measurements.json) let readers inspect the full ranges.