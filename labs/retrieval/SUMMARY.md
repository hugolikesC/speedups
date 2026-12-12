# Faster BM25 search on local text

The Python index found the top five documents **5.71× faster** than a conventional inverted index on a skewed vocabulary and **3.78× faster** on community notices. Both methods used the same lists of matching documents and term weights. The faster method narrowed the search using score bounds. Every implementation returned the same ordered document IDs and binary64 scores as a full Python scan.

Both collections contained 4,096 generated documents. The first had 4,997 distinct terms and 60 queries split equally among rare, mixed, common, missing and tied terms. The notices contained 232 distinct terms. The 48 queries covered events, hosts, ordinary questions and requests outside the collection. An exact lexical match can still be irrelevant.

## Warm search

| Microseconds per query | Skewed | Notices |
|---|---|---|
| Python full scan | 1,146.32 | 1,257.78 |
| Python inverted lists | 498.36 | 564.43 |
| Python index without packed integers | 351.85 | 510.29 |
| Python index with all strategies | **87.22** | **149.17** |
| C++ full scan, batched | 15.11 | 17.45 |
| C++ adaptive search, batched | **5.92** | **16.44** |

The table weights each group’s median wall time over nine rounds by query count. Timings include query tokenization, ranking and result construction. No method cached query results. Against the full Python scan with precomputed term weights, the Python index gained 13.14× and 8.43×.

Rare terms left little room to improve on inverted lists. The Python index took 3.88 μs against 3.91 μs. For common terms the gap widened to 201.18 versus 1,457.25 μs. Each of those queries contained a word that appeared in every document.

## How the filter works

For a selected common term, the index multiplies each weight by 2²², rounds down and packs the results into one Python integer with a 32-bit field per document. Integer operations in C can add and compare thousands of fields together. With m packed terms and field sum Q, the contribution lies between Q / 2²² and (Q + m) / 2²².

If five lower bounds reach a score, fifth place must reach it too. The filter keeps every document whose upper bound reaches that score, plus all hits on unpacked terms. It scores these candidates in the original floating-point order. Smaller document IDs win ties. Across the 12 mixed queries it scored **112 candidates**. The full scan visited 49,152 document positions. The integer operations still covered the whole collection.

The C++ scorer can visit just the matching documents or switch to a full pass. Against its own batched scan it gained 2.55× on the skewed collection and 1.06× on notices. For ordinary questions the adaptive median was slower at 24.83 versus 20.20 μs. The timing ranges overlapped.

## Setup and one-off searches

Building the reusable Python index took 233 and 235 ms in single measurements, versus 216 and 89 ms for the scan. Preparing the C++ scorer added 5.8 and 4.3 ms, excluding compilation. Packed integers alone occupied 2.92 and 4.05 MB.

If all queries are known in advance, `search_batch` counts only their terms while using full document lengths. A separate test took the first query from each group. Starting with text in memory, building, searching and releasing the index took 108 ms for five queries and 44 ms for four. The full scan took 215 and 87 ms. These are medians of three rounds.

## Reproduce

The recorded runs used CPython 3.15.3 on macOS arm64. Run from this directory with a fresh library filename.

```sh
python3 -B check_native.py ./libbm25.dylib --build
python3 -B check.py --native-library ./libbm25.dylib
python3 -B bench.py --native-library ./libbm25.dylib --no-packed-compare --cold-batch --repeat 9 --target-ms 4 --json
python3 -B bench.py --native-library ./libbm25.dylib --no-packed-compare --cold-batch --repeat 9 --target-ms 4 --notices --json
```

See [measurements](measurements.json) for ranges and [the guide](README.md) for the pruning proof and Python-only commands.