# What survives a change of corpus?

On 387 real Python files, a sorted index counted three- and four-word phrases in **2.115 µs per warm query**. An index using positions and bit masks took 24.062 µs, a gap of 11.38×. But for a single batch of twelve two-word searches, scanning the source directly took 24.01 ms. Building the sorted index and answering those requests took 112.82 ms.

The same source also exposed a sharp change in ranked retrieval. Asking for seven results instead of six disabled one of the BM25 score filters. The adaptive search went from twice as fast as a simple score vector to slower than that vector.

## Exact phrase counts

The snapshot contains 3,008,527 bytes, 379,699 words and 12,692 distinct words. A word is a maximal run of ASCII letters, digits or underscores. Case matters. Punctuation and line breaks separate words. Comments and strings count too. Matches can overlap but never cross files. This measures textual adjacency, so a match does not establish that Python executes a particular call.

For each occurrence of a word, store the next three word IDs in a single integer. Each ID uses 21 bits, with zero reserved for missing successors at the end of a file. Sort the integers separately for each first word. All continuations starting with a requested prefix occupy one interval in that order. Two binary searches find the endpoints. Their difference counts occurrences, including repeats. The packed arrays use 3,037,592 payload bytes before vocabulary and object costs.

The table gives warm CPU microseconds per query. Each group contains six fixed requests. The positions index checks starts implied by the rarest word. Masks intersect shifted bitmaps when every word is frequent. The pairs table stores counts for two-word phrases only.

| Group | Positions | Masks | Sorted | Pairs |
| --- | ---: | ---: | ---: | ---: |
| Common pairs | 201.531 | 20.792 | 1.677 | 0.823 |
| Specific pairs | 9.323 | 10.260 | 1.625 | 0.760 |
| Longer phrases | 66.927 | 24.062 | 2.115 | — |
| Single words | 0.844 | 0.792 | 0.719 | — |

Building the sorted index cost 112.77 ms versus 78.67 ms with masks. At the observed longer-phrase rates, the extra setup takes about 1,554 queries to recover. The pairs table cost just 64.45 ms to build and won both two-word groups. Even a simple filter could lose. Checking files for the longest required word before running a regular expression raised the twelve-request scan from 24.01 to 27.70 ms.

A broader sample took up to four words at every 97th starting position in each file. After removing duplicates, 13,032 distinct queries remained. Including setup and release, sorted lookup took 137.63 ms, a single pass counting only requested phrases took 146.59 ms and masks took 221.24 ms. The first two timing ranges overlapped.

## Ranked retrieval

BM25 ranks whole files using case-folded Unicode words and ignores query word order. On the same 24 requests, adaptive search took 16.82 µs per query for six results. Accumulating all posted weights into a dense vector took 34.06 µs. For seven results the times were 41.84 and 34.94 µs. The packed path requires `64 × k ≤ file count`. Fourteen searches used it at six results and none at seven. Ordered IDs and binary64 scores matched the independent full scan at every tested cutoff.

For one batch of 24 top-five requests, counting only the requested terms took 76.32 ms. The reusable adaptive index took 167.94 ms for setup, search and release. The restricted pass still reads every word to derive correct file lengths for scoring.

## Reproduce

From the retrieval directory, with the pinned commit available locally, run

```sh
python3 -B transfer.py --rank --bulk --json
```

The script reads only Python files from a fixed Git archive and verifies a digest of paths and contents. Input loading and verification are outside the timer. Results are medians of five shuffled rounds after warmup. See the [methods](TRANSFER.md) and [raw samples](transfer-results.json).