# Faster exact BM25 search on local text

For repeated top-five searches, the Python index took **87 μs per query** on a skewed vocabulary and **149 μs** on short community notices. A conventional inverted index using the same postings took 498 and 564 μs. That is a **5.71× and 3.78× speedup** over a baseline that already skips documents with no matching terms. Against a full Python scan with precomputed weights, the speedups were 13.14× and 8.43×.

These are measured times on generated text. Both workloads had 4,096 documents. The first used 60 queries split equally among rare, mixed, common, missing and tied terms. The second used 48 searches for subjects, names, ordinary questions and requests outside the notices' scope. Exactness means agreement with BM25. A lexical match can still be irrelevant.

## Where the time goes

| Warm search, μs per query | Skewed | Notices |
|---|---:|---:|
| Python full scan | 1,146.32 | 1,257.78 |
| Python inverted lists | 498.36 | 564.43 |
| Python index with integer filtering disabled | 351.85 | 510.29 |
| Python index with all plans | **87.22** | **149.17** |
| C++ full scan, batched | 15.11 | 17.45 |
| C++ adaptive search, batched | **5.92** | **16.44** |

For rare terms, visiting the matching documents is often enough. Common terms can touch nearly every row. Here the Python index stores rounded-down weights for frequent terms in separate 32-bit fields of a large integer. It can add thousands of document scores and test a threshold using integer operations implemented in C.

The threshold only rejects documents that cannot win. With $m$ packed terms and integer sum $Q$, the corresponding score lies between $Q/2^{22}$ and $(Q+m)/2^{22}$. The search keeps ambiguous ties, includes every hit on the remaining terms and recomputes the candidate scores in a fixed binary64 order. In the 12 mixed queries it scored **112 candidates** in total after filtering. The full scan examined 49,152 document positions. The filter still processes packed data across the corpus.

The optional C++ path visits touched IDs or switches to a dense pass. Compared with its own batched full scan it gained 2.55× on the skewed corpus and only 1.06× on notices. On ordinary questions it was **slower**, taking 24.83 versus 20.20 μs. The Python full scan also won on missing words, 1.37 versus 1.70 μs. All methods can recognize unknown terms immediately.

## Setup and limits

The reusable Python index took 233 and 235 ms to build, versus 216 and 89 ms for the scan. Native preparation added 5.8 and 4.3 ms, excluding compilation. Packed integers added about 2.9 and 4.1 MB respectively, beyond postings, block metadata and other objects. This trades memory for speed.

For a single known batch, `search_batch` stores counts only for query terms while retaining full document lengths. Building, answering one query per group and releasing the index took 108 and 44 ms, versus 215 and 87 ms with the full-scan implementation. These times start with text in memory. The saved SQLite index is an alternative for later sessions.

## Reproduce

The measurements used CPython 3.15.3 on macOS arm64. Run in this directory with a new library filename.

```sh
python3 -B check_native.py ./libbm25.dylib --build
python3 -B check.py --native-library ./libbm25.dylib
python3 -B bench.py --native-library ./libbm25.dylib --no-packed-compare --cold-batch --repeat 9 --target-ms 4 --json
python3 -B bench.py --native-library ./libbm25.dylib --no-packed-compare --cold-batch --repeat 9 --target-ms 4 --notices --json
```

Warm results weight each group's median wall time by query count. They include tokenization and result construction, with no query-result cache. Every method matched the ordered IDs and exact floating-point scores, including ties. Timings vary with host load. See [recorded runs](measurements.json) for ranges and [the guide](README.md) for pure Python commands, file formats, tests and the pruning proof.
