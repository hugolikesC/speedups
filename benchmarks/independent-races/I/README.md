# Counting documents containing two terms

A local text index stores one sorted list of document IDs per term. This query returns the exact number of documents containing both requested terms. A document appears once per term, regardless of how often it contains the word.

The synthetic archive has 96 sections of 1,024 local IDs each. All six terms have 121 postings per section, or 11,616 each. The three requests therefore have the same list lengths. Their order and overlap differ.

| Request | Document distribution |
|---|---|
| `i-invoices` | The terms are interleaved across each section. |
| `i-manuals` | The terms occur in different parts of each section, with a narrow region of overlap. |
| `i-revisions` | Both terms share a wider region between their separate runs. |

The posting lists are the input. A search engine already maintains them to serve single-term lookups. Every procedure gets the same six lists and the requested pair. Building the index from raw documents is outside scope. Each request includes both lookups and all temporary storage. There are no precomputed intersections.

## Methods

* **Direct** marks the shorter list in a fresh byte array. `operator.itemgetter` gathers the marks at all IDs in the other list. Summing these bytes counts each shared document once.
* **Marks** uses the same method in groups of at most 512 IDs. The first group includes allocation of at most 96 KiB. Splitting either pass into groups preserves the count.
* **Seek** takes at most 24 cursor steps per block. A match counts once and advances both cursors. Otherwise the smaller ID cannot occur in the other remaining list. After advancing once, a cursor still behind can skip more IDs by binary search over at most 4,096 positions. The search skips only strictly smaller IDs. A match at the excluded upper endpoint remains eligible on the next comparison.

Each generator yields `None` and returns the integer count at completion. Closing it discards local state. Seeking can skip long gaps but may do many comparisons when the lists interleave. Splitting the marking pass adds overhead to an inexpensive direct method. Both procedures assume strictly increasing, duplicate-free IDs in the range 0 through 98,303. Duplicates or unsorted inputs can give wrong counts. The compact ID range keeps direct marking economical.

## Check locally

Use Python 3.10+ with its standard library and assertions enabled.

```sh
python3 -B check.py --quick
python3 -B check.py --time --seed 71
```

The checks use independent set intersections, exhaustive small lists, block and search boundaries, invalid IDs and generator restarts. The optional timings give median process CPU microseconds from five randomized rounds on one generated index. They include generator construction and the simple checking loop, with each method running alone. Changing the seed generates a new index.
