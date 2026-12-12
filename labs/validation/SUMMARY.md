# Faster JSON validation when most of a record stays the same

Validating 16 unseen inventory snapshots took **1.479 ms** of CPU time after learning from eight snapshots. Full validation took **67.476 ms**. That gives a **45.62× speedup** for the second batch. A moving edit gave **35.75×**. No complete document appeared twice in either run.

Each synthetic snapshot describes 1,024 bins, with part numbers, locations, quantities, labels and lot data. The output is one boolean per UTF-8 document. An application that needs the decoded tree still has to build it.

## What the validator reuses

A fully checked document establishes the boundaries of complete JSON values. Later inputs must match the saved keys, punctuation and unchanged values exactly. The validator checks each changed value under its original schema and depth. It can compare consecutive values as a block and merge stable runs between frequently edited positions. Every byte must be accounted for. A failed comparison can trigger a full parse because a different structure might also be valid.

In the fixed case, each document had a new capture number and audit time. One bin alternated between two lot states, so the large array itself had only two versions. The validator rechecked **40 child values** across the 16 new documents, totaling 2,573,536 bytes. In the moving case, a different bin changed status and gained a label each time. The validator rechecked 64 child values. These edits did not accumulate. For these objects, a thirteenth changed slot triggers a full parse.

Sliding arrays use a separate check. The validator matches the complete retained suffix at known element boundaries, then checks every appended item. In a [test of 24 distinct arrays](measurements.csv) of 96 nested events, the window moved by one event each time. Two full parses and 22 single-event updates took 1.333 ms from a cold start, compared with 6.490 ms for full validation.

## Costs and limits

The [five-round results](forward.csv) are median CPU milliseconds per batch. Cold includes schema construction and layout learning. Forward uses the same validator on new snapshots. Full is the faster of two ways of invoking the standard JSON decoder with compiled schema checks. Memoized adds a conventional whole-row LRU to a reused decoder, with the same 1.5 MiB source-byte allowance as the adaptive method.

| Changes | Phase | Rows | Full | Memoized | Adaptive |
|---|---|---:|---:|---:|---:|
| Same bin | Cold | 8 | 35.357 | 35.483 | 12.670 |
| Same bin | Forward | 16 | 67.476 | 73.508 | 1.479 |
| Moving bin | Cold | 8 | 38.514 | 45.809 | 14.689 |
| Moving bin | Forward | 16 | 76.720 | 111.745 | 2.146 |
| All bins new | Cold | 8 | 33.345 | 33.591 | 34.564 |
| All bins new | Forward | 16 | 72.390 | 69.068 | 69.192 |

In a [separate setup test](setup.csv) with fixed edits, schema construction took 86 µs, the first row 4.906 ms and the second row including layout construction 7.633 ms. The default budgets allow 1 MiB of whole rows and 512 KiB of layout text. Python objects, Unicode storage and temporary data cost extra. No memory saving is claimed.

All-new inventories offered little benefit. For 128 small, distinct telemetry rows, cold validation took 0.551 ms versus 0.441 ms for full decoding. On exact batch replays, conventional memoization was faster in 40 of 44 cases. [Incremental checks](streams.csv) help when an early error lets the reader skip later chunks, but they add work on valid records.

## Reproduce

Run from this directory with Python 3.10 or newer. The recorded measurements used Python 3.15.3 on macOS arm64. Each pass uses fresh byte buffers. Timing excludes data generation and I/O.

~~~sh
python3 -B check.py --sweep
python3 -B bench.py --suite forward --rounds 5 --csv
python3 -B bench.py --suite setup --rounds 5 --csv
~~~

The [README](README.md) defines the supported profile. The [correctness notes](CORRECTNESS.md) explain the required token boundaries and independent field constraints.