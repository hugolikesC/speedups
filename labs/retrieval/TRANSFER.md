# Searching the source snapshot

Run from this directory with Python 3.10 or newer. The phrase-count experiment uses the standard library. The optional ranking comparison also uses the local retrieval modules.

```sh
python3 -B transfer.py
python3 -B transfer.py --bulk --rank --json
```

By default the script reads a local Git archive from the pinned commit. It never downloads or executes the source, or unpacks files to disk. To save an archive for later use, run the following with an unused output filename.

```sh
git -C ../.. archive --format=tar e28835cc2b0d0aa1d36b77d0e83bac28f60967a6 -- '*.py' > source.tar
```

If the output was saved as `source.tar`, pass `--archive source.tar` to skip Git. The script sorts members by path and checks a SHA-256 digest. Each UTF-8 path and each raw file body is preceded by its own eight-byte big-endian length. Filenames never enter the search.

## Use the phrase index

```python
from transfer import SuffixIndex, sources

index = SuffixIndex(sources())
assert index.count((b"for", b"i", b"in", b"range")) == 567
```

The constructor accepts an iterable of byte strings, one per document. Supply a tuple of one to four nonempty ASCII words containing letters, digits or underscores. Up to 2,097,151 distinct words fit. A change to the documents requires rebuilding the index.

For each file, scan the words in reverse. Store the current three-ID suffix under the next word encountered, then shift the suffix right by 21 bits and prepend that word's positive ID. A fresh file starts with all zeros. With `d` query words, the first identifies a bucket. The remaining words define a left-aligned lower bound `p`. The exclusive upper bound is `p + 2**(21*(4-d))`. A one-word request uses the bucket size directly.

## Read the measurements

[Raw results](transfer-results.json) give five process CPU samples per cell, with method order shuffled each round after an untimed warmup. The source bytes, queries and decoded text for ranking are already in memory. All per-index preprocessing is charged. No answers are cached. Python may reuse compiled regex patterns.

* `fresh_ms` and `bulk_ms` give cumulative milliseconds through setup, first answers and release. One-shot methods do their work during the call. The fresh phrase batch contains the twelve pairs. The fresh BM25 batch contains all 24 requests at five hits each.
* `warm_us` gives microseconds per query, including query preparation. Each sample runs a phrase group 16 times, or once for raw scans. Ranking uses four passes. The broader sample uses every 97th start with four words available, taking each width from one to four and removing duplicates.
* `positions` verifies matches at the least frequent word's offsets. `masks` switches to shifted bitmaps when every query word occurs at least 512 times. A zero between files prevents accidental matches. `pairs` counts all bigrams. `selected` counts only requested windows.
* Ranking uses whole files as documents. The dense vector, unpruned postings and adaptive search share the same postings. `mask_layer` adds the separate BM25 accelerator from [the challenge](CHALLENGE.md).

Every measured method is checked against regex token windows or an independent full ranking with hexadecimal score comparisons. The recorded run used CPython 3.15.3. Phrase counts, bulk results and ranking digests agreed across CPython 3.13, 3.14 and 3.15. The [summary](TRANSFER_SUMMARY.md) covers both wins and losses.
