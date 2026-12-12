# When can a log encoder skip yesterday’s comparisons?

Two copies of a meter log have identical old records but were loaded separately. Their cursors share no event objects. Comparing them afresh at each update can reread the entire prefix. Remembering one verified comparison cut a 128-update batch from **14.89 to 9.22 ms** including setup and restoration. An optimized flat buffer achieved **9.23 ms**. The larger gains below apply only to encoding on already built histories.

Run in this directory with Python 3.10 or later and no extra packages.

```sh
python3 -B challenge.py
```

## Same bytes, different searches

The original encoder uses `version_log.diff`. The flat alternative, `Rows`, keeps two arrays of encoded lines. On a rewind it replaces the changed tails and resumes comparisons from the last verified position that survives on both sides. `Pair` keeps just two immutable cursors and a verified common length. Both reuse the direct append path and emit identical JLD1 frames. The saved work changes CPU cost without shrinking the patches. The code uses private cursor fields and assumes valid, immutable histories. Use a separate encoder per ordered feed. Retaining two cursors can keep their entire histories alive.

Suppose the last pair agreed for exactly *k* rows. Find how many rows on each side still belong to its old history by identity. Let *t* be the smaller count. If *t* exceeds *k*, the old mismatch survives. Otherwise the first *t* rows still agree. Walk backwards over the remaining overlap, remembering the earliest unequal line. For more than 64 remaining rows the implementation falls back to the original search. The threshold affects cost only. When both sides append once, a previous mismatch survives or exactly one new row needs comparison. Different lengths can require looking up that row in the longer history. No step infers equality from a digest.

## Local measurements

Each cell lists the original encoder, Rows and Pair in that order. These are median wall times on Python 3.15.3 over five shuffled rounds after one warm-up. Each batch starts with a 45,994-byte checkpoint of 1,024 synthetic readings and one comparison, followed by 128 updates.

| Workload | Wire bytes | Full batch in ms | First patch in µs | Warm encoding in ms |
| --- | ---: | ---: | ---: | ---: |
| Repair | 16,888 | 14.89 / 9.23 / 9.22 | 40.21 / 58.21 / 40.25 | 5.4603 / 0.0773 / 0.0655 |
| Lag | 15,692 | 14.57 / 9.04 / 8.98 | 39.79 / 57.79 / 40.00 | 5.5552 / 0.0595 / 0.0429 |
| Direct | 15,692 | 4.66 / 4.71 / 4.67 | 0.38 / 0.58 / 0.50 | 0.0222 / 0.0273 / 0.0270 |
| Switch | 15,692 | 27.49 / 31.83 / 25.54 | 75.58 / 105.42 / 62.13 | 5.8086 / 10.3679 / 6.1049 |

Lag keeps one feed a reading behind. Repair also introduces a provisional value every fifth reading and corrects it one update later. Pair was about **1.6×** faster end to end than the original in both runs. For warm encoding alone, the original took 83× as long as Pair on Repair and 129× on Lag. Rows took **1.18× and 1.39×** as long respectively. The two cached methods were close in total time.

Direct uses a physically shared parent. The original append shortcut wins on warm encoding. Switch alternates two independent feed pairs through one encoder. The useful ancestry disappears and both caches lose their warm advantage. Use the direct encoder for isolated pairs or streams without persistent ancestry. Small timing differences vary with load.

Full batches include loading the cursors, ingesting updates, encoding and restoring each frame to a cursor. Direct loads once, Lag and Repair twice, Switch four times. First and warm are separate encoder timings on prebuilt cursors. First includes encoder construction and the initial comparison. Warm covers the next 128 patches. File access, transport, generation and dumping full histories are excluded.

Outside timing, a flat scan checks the retained count and suffix, all three encoders must agree byte for byte, and every restored dump must equal its target. Extra tests cover rewinds, switches, unequal lengths, mismatches, signed zero and distinct numeric encodings.
