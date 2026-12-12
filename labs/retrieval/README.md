# Exact BM25 search for local text

[Measured results and trade-offs](SUMMARY.md) · [Run the checks](check.py) · [Transfer to 387 source files](TRANSFER_SUMMARY.md)

Build an index once and ask many lexical queries. Each search returns the
same document IDs, tie order and binary64 scores as the included full
document scan. The index uses sorted postings for sparse queries and
integer bounds to narrow the candidate set for common words. Every
candidate that needs a new score gets the original floating-point
calculation.

Python 3.10+ with the standard library is sufficient. The optional
C++17 scorer runs through `ctypes`. No installation, downloads or
background services are required.

## Try it

From this directory run the following commands.

```sh
python3 -B check.py
python3 -B bench.py
printf '%s\n' 'apple orchard' 'late train' 'apple orchard' 'rain' |
  python3 -B search.py --text - -q apple -k 3
```

The two identical documents rank first, with IDs 0 and 2. ID 1 wins
the remaining zero-score tie. Use `--positive-only` to omit that row.
Document IDs always start at 0.

### Use from Python

```python
from sparse import SparseBM25
from excerpts import prepare_excerpts

docs = ["apple orchard", "late train", "apple orchard", "rain"]
engine = SparseBM25(docs)
hits, work = engine.explain("apple", k=3)
assert [doc for doc, score in hits] == [0, 2, 1]
assert engine.search("APPLE apple", 3) == hits
print(work.plan)
print(prepare_excerpts(docs, hits, max_bytes=128).text)
```

From the parent directory, use `from retrieval import SparseBM25,
prepare_excerpts`. A generator of strings also works as input to the
index. The index keeps numerical postings and normalized vocabulary.
Keep the source documents separately to display excerpts. Use an
unchanged index across concurrent readers.

### Search a known batch once

```python
from sparse import search_batch

queries = ["apple", "train"]
assert search_batch(iter(docs), queries, k=3) == [
    engine.search(q, 3) for q in queries
]
```

For a small set of queries known up front, this reads the documents
once and stores posting lists only for the union of query tokens.
Every row and every token still contributes to length normalization.
No incomplete index is returned. For repeated interactive requests,
build the reusable index instead.

### Search files

```sh
python3 -B search.py --text notes.txt -q "summer fruit" -q "weekend train" -k 8
python3 -B search.py --jsonl records.jsonl --field body --queries searches.txt --explain
python3 -B search.py --text notes.txt -q rain --excerpt-bytes 512 --positive-only
```

* `--text` reads one UTF-8 document per line, including blank lines.
  `--jsonl` reads one JSON string or object per line. The object field
  defaults to `text`. Escape internal line breaks with `\n` inside JSON.
* `-q` is repeatable. `--queries` adds one query per line. Use `-`
  as the filename for one input stream. Each query produces a JSON
  object on its own line with `id` and `score` for every hit.
  Source-text searches with only inline queries use the restricted
  batch path unless saving, explaining or using the native library.
* `--explain` adds the chosen plan and work counts. The document
  count tracks documents scored during the query. Head lookups can
  reuse previously computed scores. A packed comparison processes
  many documents in one integer operation.
* `--excerpt-bytes` includes an `excerpt_jsonl` string of positive
  hits in rank order. The cap is on the UTF-8 **content** of that
  string, including the JSON fields, escaping and separating line
  feeds. The enclosing result object takes additional space. The
  last excerpt can be a Unicode code-point prefix. A grapheme may
  contain multiple code points.
* `prepare_excerpts` optionally accepts a whole-output `cost` function
  and `max_cost`. The returned output satisfies both limits. The
  prefix search finds the longest fitting cut for nondecreasing
  costs. Other deterministic costs can leave space unused.

### Reopen a saved index

```sh
python3 -B search.py --text notes.txt --save-index notes.db
python3 -B search.py --index notes.db -q "summer fruit" --explain
python3 -B search.py --index notes.db --queries -
```

The SQLite file stores document IDs, vocabulary, parameters and exact
weights. It omits the original text. Rebuild after changing the corpus.
Keep this file private if the terms or their document associations
are sensitive. Saving creates a **new** path on a filesystem supporting
hard links. A competing or existing file is preserved.

```python
from pathlib import Path
from storage import DiskBM25, save

save(engine, Path("orchard.db"))
with DiskBM25(Path("orchard.db")) as disk:
    assert disk.search("apple") == engine.search("apple")
```

Open one reader per thread. It validates the header, then loads and
checks postings on demand. The default cache retains up to 16 terms and
16 MiB of raw posting arrays per reader. The current query, auxiliary
structures, Python objects and SQLite cache take extra memory. Read
indexes you trust. Checksums catch accidental corruption and do not
authenticate a file. Use the source-text mode for excerpts or native
scoring. When opening a saved index for a single inline query without
an explanation, the command uses `DiskBM25(path, single_query=True)`.
This skips building block bounds and packed lanes on first read. It
preserves exact results. The default reader is better for repeated
use and can report a different plan.

## Exact ranking contract

Tokenize with `re.findall(r"\w+", text.casefold())` using Python
Unicode rules. Underscores are word characters. Punctuation splits
words. There is no stemming, accent folding, stop list, phrase matching
or extra Unicode normalization. The query is a set of tokens. Repeated
query words have no extra weight.

Let $N$ count all documents including empty ones. For term $t$,
let $df_t$ count documents containing it, $f$ count its occurrences
in a document, and $\ell,\bar\ell$ be the document length and mean
length in tokens. Defaults are $k_1=1.2$ and $b=0.75$. For $f>0$
the term contribution is

$$
 \log\!\left(1+\frac{N-df_t+0.5}{df_t+0.5}\right)
 \frac{f(k_1+1)}{f+k_1(1-b+b\ell/\bar\ell)}.
$$

Missing terms contribute zero. The mean is set to 1 for an empty or
all-empty corpus. Use finite $k_1\ge0$, $0\le b\le1$ and parameters
that keep intermediate values finite. The implementation uses
`log1p` and adds weights in increasing `(df, token)` order. Comparing
outputs on the same host avoids small differences between math libraries.
The native extension consumes those very same Python-computed weights.

Rank by descending score, then by ascending ID. For integer `k >= 0`
the result always contains `min(k, N)` entries. When necessary the earliest
unused IDs fill the remaining places with positive zero. A zero score
can occur on every document, including for an empty query.

## Why pruning preserves the answer

The full-scan [oracle](oracle.py) precomputes per-document dictionaries
and uses a bounded heap or stable sort. The [sparse implementation](sparse.py)
stores increasing 32-bit document IDs and binary64 weights by term.
It chooses among the following exact strategies.

1. **Ranked heads.** Each term keeps its best 16 entries by default.
   A short single-word query can return these directly. A larger
   request scans the term's postings.
2. **Selective queries.** The kth best score of any single term is a
   lower bound on the final kth score because contributions are
   nonnegative. If the sum of maxima for a suffix of the ordered
   terms is strictly below this bound, it suffices to score documents
   matching the prefix. When just one term remains, its top k
   documents and the prefix matches suffice even without this
   inequality. Any other document has at least k predecessors on
   that term alone, and those predecessors can only gain.
3. **Packed integer bounds.** A sufficiently frequent term can store
   one 32-bit lane per document in a Python integer. The lane holds
   $q_i=\lfloor 2^{22}w_i\rfloor$ for term weight $w_i$.
   For $m$ packed terms, the sum of lane maxima plus $m$ must
   be below $2^{31}$. Consequently addition has no inter-lane
   carries. For a document with sum $Q$, the contribution from
   these terms lies between $Q/2^{22}$ and $(Q+m)/2^{22}$.
   These endpoints are exactly representable at every partial sum.
   Monotonicity of floating-point addition therefore preserves the
   bounds even with intermediate rounding.

   Set the high bit of every summed lane. Subtract a replicated
   integer threshold $T<2^{31}$. No lane can borrow from another.
   Precisely the lanes with $Q\ge T$ keep the high bit. A mask
   and population count test all documents together. A bounded
   search finds a threshold passed by at least k documents. All
   documents with $Q\ge T-m$, **including ties**, and all hits of
   unpacked terms are rescored exactly. Every omitted document must
   have score strictly below $T/2^{22}$. Broad ties, large scores
   or too many candidates trigger another exact plan.
4. **Block maxima.** For dense postings, sum each term's maximum
   weight in each document block, using query order. The result
   bounds every score in the block by monotonicity. Visit blocks in
   descending bound order and then ascending block ID. Stop only
   when even the block's smallest ID at its upper score cannot
   improve the worst retained hit.
5. **Ordinary inverted search.** For other queries accumulate only
   the matching postings, then choose winners. This is also exposed
   as `search_unpruned` for direct comparison.

The size thresholds are performance choices. `packed=False` disables
integer lanes. `head_size=0` disables the short head lists. Block
width defaults to 64. Small sparse queries can approach the cost of
their posting lists. The packed path still processes data proportional
to corpus size, using integer operations implemented in C. Large ties,
large k and common terms can require scanning nearly every document.
Index construction, the extra head lists, masks and block metadata
are costs to consider for one-off searches.

## Optional C++17 scorer

Build only on explicit request, using a local compiler. On macOS run

```sh
python3 -B check_native.py ./libbm25.dylib --build
python3 -B check.py --native-library ./libbm25.dylib
python3 -B bench.py --native-library ./libbm25.dylib
```

On Linux substitute `./libbm25.so`. Supply a fresh library path to
`--build` on a filesystem with hard links. Omit that flag to reuse the
file. The [wrapper](native.py)
uses strict floating-point compiler flags. It packs the posting
arrays once and allocates 12 bytes of scratch per document per active
thread. The [C++ implementation](native.cpp) reuses touched-document
buffers and can combine the longest posting with final ranking. It
selects a full scan for dense workloads. A local trusted library is
required. No code is compiled at import.

```python
from native import NativeBM25
fast = NativeBM25(engine, "./libbm25.dylib")
assert fast.search_many(["apple", "train"]) == [
    engine.search("apple"), engine.search("train")
]
```

The wrappers also support `search_scan` and `search_many_scan`.
These native references accumulate all matching contributions, then
inspect every document for known queries. They use the same posting
snapshot, numeric precision, heap rules and Python query processing.
The full scan is an important comparison for common terms. Calling
native code can add overhead for small or empty queries.

## Verification and timing

```sh
python3 -B check.py
python3 -B bench.py --no-packed-compare
python3 -B bench.py --cold-batch
python3 -B bench.py --notices
python3 -B bench.py --documents 6000 --tokens 48 --per-group 12 --repeat 7 --json
python3 -B bench.py --text notes.txt --queries searches.txt -k 10
```

[check.py](check.py) needs the standard SQLite module and a temporary
directory on a filesystem with hard links. It compares ordered IDs and exact floating-point
scores against an independent scan. The scan itself is tested against
a literal token-count calculation. The tests exercise all search
plans, adjacent floating-point values at a cutoff, identical scores
across blocks, guard-bit overflow fallback, a deliberately misleading
rounded ranking, Unicode, zero padding, malformed saved data, file
modes and excerpt budgets. The optional native tests cover concurrent
readers, batch boundaries and both native search strategies.

[bench.py](bench.py) uses the original [fixture generator](data.py).
The default corpus deliberately contains rare document identifiers,
a ubiquitous word, topic clusters and equal-score groups. It measures
rare, mixed, common, missing and tied queries separately. `--notices`
generates short community notices and questions from original templates.
Some questions have no relevant answer even though they share words
with notices. Both workloads are synthetic. Use your own line files
to measure representative queries.

The benchmark verifies all IDs and hexadecimal scores before timing,
warms the indexes, calibrates short batches and rotates method order.
Each timed batch includes query tokenization, scoring, selection and
returning lists of results. No query result cache is used. Input
generation and build times are separate. One-time native compilation
and file output are excluded. Per-group values are medians of elapsed
microseconds per query over the repeated batches. The summary divides
query-count-weighted **times** to compare methods. The JSON report also
records ranges, process CPU medians, array payload sizes, actual plans
and a result digest. Sizes are partial estimates. Packed integer sizes
include their Python headers. Array sizes count payload only. None of
these estimates measures total process memory. The inverted baseline
shares the reusable sparse index. The estimated break-even query count
amortizes its measured extra build time over the mean warm saving
relative to the Python scan, excluding first-use masks and native
scratch. It varies with the workload.

The optional `--cold-batch` test takes the first query from each group
and measures the entire build, query and teardown three times, with
methods rotating through all three positions. It reports the median
elapsed milliseconds for the batch, starting with text already in
memory. It checks the restricted-vocabulary result against both full
indexes. It makes no claim about cold operating-system file caches.
