# Faster validation when most of a record stays the same

Sixteen new inventory snapshots took **1.479 ms** of CPU time to validate after eight earlier snapshots had established the layout. The faster of two full JSON decoders took **67.476 ms** for the same work. That is **45.62× faster** on this input. Moving the edited bin between snapshots still gave **35.75×**. Every snapshot differed from every earlier one. There were zero whole-record cache hits.

These are local software measurements on synthetic inventory data. Each snapshot describes 1,024 bins, including part numbers, locations, quantities, measurements, labels and lot information. The task is to return a validity decision for each complete UTF-8 document. Applications that need the entire decoded tree will still have to build it.

## What gets reused

The first checked snapshots establish where complete JSON values begin and end. Each following snapshot must match all fixed keys, punctuation and unchanged text exactly. The validator decodes changed values and checks them against the original child schemas at their original depths. Groups of consecutive fields are compared together. Stable groups between frequently edited positions can be joined into larger literals.

In the fixed-location run, the validator rechecked **40 child values across 16 documents** containing 2,573,536 input bytes. Capture numbers and audit details changed each time, and the lot status in one bin alternated. In the moving-location run, it rechecked 64 child values. Every input byte still matters. A mismatch that prevents this shortcut sends the document to the full parser. Neither fingerprints nor a guess about field order can establish validity.

A separate path handles sliding arrays. It checks the entire retained suffix against known element boundaries, then validates each appended item. For 24 distinct arrays of 96 nested events advancing by one event, the first two arrays were decoded in full. The next 22 updates checked one new event each. That whole cold batch took 1.333 ms versus 6.490 ms for full validation.

## Costs and limits

The following [five-round measurements](forward.csv) are median CPU milliseconds per batch. Cold includes schema construction and learning. Forward continues with previously unseen snapshots. The memoized baseline wraps a reused standard decoder and specialized schema checks in a conventional LRU with the same 1.5 MiB source-byte allowance.

| Changes | Phase | Rows | Faster full decoder | Memoized | Adaptive |
|---|---|---:|---:|---:|---:|
| Same bin | Cold | 8 | 35.357 | 35.483 | 12.670 |
| Same bin | Forward | 16 | 67.476 | 73.508 | 1.479 |
| Moving bin | Cold | 8 | 38.514 | 45.809 | 14.689 |
| Moving bin | Forward | 16 | 76.720 | 111.745 | 2.146 |
| All bins new | Cold | 8 | 33.345 | 33.591 | 34.564 |
| All bins new | Forward | 16 | 72.390 | 69.068 | 69.192 |

In a [separate setup test](setup.csv) on fixed-location edits, schema construction took 86 µs, the first row 4.906 ms and the second row including layout construction 7.633 ms. The validator can retain up to 1 MiB of row bytes plus 512 KiB for layout text. Python objects, Unicode storage and temporary data cost extra. No memory saving is claimed.

All-new inventories offered little benefit and were slower at startup. On 128 small, distinct telemetry rows, cold validation took 0.551 ms versus 0.441 ms. Full incremental checking also costs extra on valid inputs. It helps most when an early bad field lets the reader discard later chunks. The [stream measurements](streams.csv) include failures at both ends of the record.

## Reproduce

Run in this directory with Python 3.10 or newer. The measurements used Python 3.15.3 on macOS arm64. Timers exclude data generation and I/O. Each pass uses fresh byte buffers.

~~~sh
python3 -B check.py --sweep
python3 -B bench.py --suite forward --rounds 5 --csv
python3 -B bench.py --suite setup --rounds 5 --csv
~~~

The [README](README.md) gives the exact input profile and more workloads. The [correctness notes](CORRECTNESS.md) explain why the shortcuts require complete value boundaries and independent field constraints.
