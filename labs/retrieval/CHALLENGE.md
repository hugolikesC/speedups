# When do exact BM25 score masks help?

For short searches over a generated clothing catalogue, `MaskIndex` took **6.94 μs per warm query**, 41.42× faster than the adaptive Python index and 1.74× faster than its batched C++ scorer. The same code slowed down identifier lookups. If the whole query batch is known upfront, the existing `search_batch` finished first on every collection tested here.

## Reproduce

Run the three new cases with Python 3.10 or newer.

```sh
python3 -B challenge.py
```

For the full comparison, add both original collections and the optional C++ library. Use a fresh filename for the build, or skip the first command to reuse a library. On Linux substitute `libbm25.so` in both commands.

```sh
python3 -B check_native.py ./libbm25.dylib --build
python3 -B challenge.py --transfer --native-library ./libbm25.dylib
```

To search your own immutable collection, wrap the regular in-memory index.

```python
from challenge import MaskIndex
from sparse import SparseBM25

index = MaskIndex(SparseBM25(["navy cotton shirt", "green wool vest", "navy vest"]))
print(index.search("navy vest", k=2))
```

## Measurements

Each cell for a reusable method gives **setup ms / first batch including setup ms / warm μs per query**. The last column gives the entire one-shot batch in ms.

| Input | Queries | Adaptive Python | Masks | Native batch | One-shot |
|---|---|---|---|---|---|
| Catalogue | 40 | 30.35 / 41.89 / 287.60 | 34.72 / 35.03 / 6.94 | 31.60 / 32.17 / 12.10 | 28.50 |
| Identifier | 40 | 29.61 / 29.84 / 4.91 | 34.45 / 34.72 / 5.95 | 30.69 / 30.83 / 2.27 | 13.56 |
| Added notes | 40 | 39.09 / 45.48 / 155.69 | 44.30 / 49.19 / 114.82 | 40.42 / 41.00 / 12.11 | 30.66 |
| Notices | 48 | 111.59 / 117.12 / 113.19 | 126.14 / 131.46 / 110.98 | 112.81 / 113.51 / 12.85 | 59.67 |
| Skewed | 60 | 140.21 / 143.93 / 56.62 | 151.88 / 155.56 / 60.20 | 143.96 / 144.29 / 4.00 | 76.63 |

CPython 3.15.3 on macOS arm64, 4,096 generated documents per case, top five. After warmup, five rounds rotated a shuffled method order. Each warm sample repeated a shuffled batch five times. Figures are medians over whole batches, so they differ from weighting separate group medians. Timing starts with text in memory. It excludes compilation, verification and teardown of reusable indexes. One-shot timing includes release of its temporary index. No query results are cached.

On the catalogue the masks added 4.37 ms of setup over adaptive Python and saved about 0.281 ms per warm query. That suggests roughly 16 queries to recover the extra setup at these rates. The corresponding estimate against native batch search is about 605 queries, excluding compilation. Both estimates depend on the query mix.

The catalogue has six categorical fields, a unique code and optional promotion text. Thirty-one queries had at least five simultaneous peak scores. Five more could restrict scoring to complete matches. Four requested conflicting tags. The 115 masks represent 58,880 bytes at full bit width before Python object overhead, in addition to the base index.

All 40 code lookups fell back to ordinary search. Adding short notes changed document lengths and reduced the warm Python gain to **1.36×**. The original notices had 21 shortcuts in 48 queries, with overlapping timing ranges. All 60 skewed queries fell back. A failed shortcut can add planning and tokenization work.

## Why ranking is preserved

The accelerator handles two to five known terms, each in at least a sixteenth of the collection, and k up to 32. Each bit represents a document. For a term with up to four distinct positive weights, masks group documents by exact binary64 contribution, including a separate zero group. Intersecting these groups in the original term order gives the same running scores as a document scan. Equal subtotals can merge and split again. Within a score, the highest bit gives the smallest ID.

For the fast path, let H be the best possible prefix score and D an upper bound for prefixes that missed a peak. With current peak p and next weight s, update D to max(D + p, H + s), then H to H + p. Each addition is monotone, including rounding. Setting s to zero instead bounds documents missing a word. If at least k complete matches exist and the sum of positive minima exceeds this bound, only complete matches need scoring. Both shortcuts require strict separation so a tied earlier ID cannot be lost.

With more varied weights, the index can rescore up to 96 full matches and compare the kth score with that missing-word bound. Two identical posting lists can reuse the first list’s ranked hits because finite doubling is exact. Large or unsupported searches use ordinary retrieval. The script checks ordered IDs and hexadecimal scores against an independent sort from raw text, including rounding ties and the 64-group cutoff.
