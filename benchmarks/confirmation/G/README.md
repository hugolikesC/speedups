# Structured imports and label normalization

Run from this directory with CPython 3.10 or later. Both commands use only the standard library.

```sh
python3 -B check.py
python3 -B check.py --seed 3701 --measure
```

`cases.py` stands alone. For an integer seed, `cases(seed)` returns four `(name, fn, make_items, key)` tuples. The reference output is `[fn(item) for item in make_items()]`. Keep every position, including duplicates. A supplied key guarantees that equal keys produce equal results. With `None`, compare entire inputs for equality.

| Batch | One input | Immutable result |
| --- | --- | --- |
| `g-media` | Bare media type | Lowercase family, subtype stem and final suffix after `+`, or an empty suffix |
| `g-cartons` | CSV stock and three sides in mm | Stock, volume in cubic mm and surface area in square mm |
| `g-departments` | Product code, tab and department path | Two normalized path components |
| `g-orders` | UTF-8 JSON order with quantity and unit price pairs | Order number, item count and total cents |

Only `g-departments` supplies a key. This key extracts the whole field after the tab. The importer uses that field alone. It applies Unicode NFKC and case folding, splits on slashes and collapses whitespace in each component. Reusing an answer across equal keys is exact for this output. It would lose information if the result included the product code.

## Data and repeatability

`g-media` reads up to 256 KiB of the local standard library's `mimetypes.py`. A line pattern selects ASCII media types in single-line extension mappings. It preserves occurrences before shuffling. It can miss reformatted entries or include examples with the same layout. It does not load system MIME databases or ship source text. When the source is unavailable or the match count falls outside 16 to 8,192, the generator uses 192 synthetic labels with 144 distinct values. The checker prints the source in use. Pin the Python distribution as well as the seed to reproduce the same corpus.

The other three batches use generated catalogues and orders. A local seeded generator draws these first. Text factories decode stored bytes and the byte factory encodes stored text. Each occurrence gets a fresh object. No factory hashes the new items or evaluates the transformation. The checker compares three live lists, ordered reference results, reversed replay, key consistency, the fallback labels and global random state. Its distinct counts use separate inputs from timing.

## Direct timing example

CPython 3.15.0 on macOS arm64, seed 3701, using the installed media mapping. After correctness checks, 12 rounds rotate the four batches. `cases` includes reading the mapping and preparing all templates. `make` creates one fresh list. `direct` times the list comprehension including output allocation. Results are released after timing. Each line reports median process CPU in microseconds followed by all 12 readings. These are direct costs only.

```text
cases                  2910.50   4891 3522 2997 2985 2923 2879 2885 2870 2875 2898 2940 2869
g-media make             12.50   47 15 12 13 12 14 12 12 12 14 12 13
g-media direct           42.00   109 44 52 40 41 42 41 42 42 44 41 40
g-cartons make           71.00   172 74 80 71 69 71 71 70 70 74 71 70
g-cartons direct       1615.00   2608 1608 1622 1523 1586 1657 1527 1637 1648 1660 1576 1591
g-departments make       83.00   187 86 84 82 84 83 83 81 81 81 83 82
g-departments direct   1043.00   1673 1046 1049 1038 1041 1045 1027 1057 1032 1025 1052 1029
g-orders make            22.00   27 22 22 23 22 22 21 21 22 21 21 23
g-orders direct        1005.00   1056 1061 1007 997 994 1028 994 1011 1003 1069 983 993
```
