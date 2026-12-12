# Shared prefixes for documents and repeated records

Store common text or bytes once, search every complete document, compute
checksums, and assemble compact JSON with a fixed reference section. All code
runs locally with the Python 3.10+ standard library.

Use **PrefixBatch** when your application already has a template and variable
tails. Use **FactoredBatch** to find groups in existing rows when you can reuse
the result. For a single search over short, separate strings, start with
Python's built-in `find`.

## Run the checks and benchmarks

Run these commands in this directory. No installation or input files are needed.

```sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B bench.py --json
python3 -B order_checks.py --benchmark --size 768 --repeat 7
```

The same entry points work as `python3 -B -m records.check` and
`python3 -B -m records.bench` from the parent directory. The import examples
below use that parent directory.

## Search without constructing every row

```python
from hashlib import sha256
from records import PrefixBatch

batch = PrefixBatch(b"region/", [b"blue", b"black", b"red"])
assert batch.find(b"/bl") == [6, 6, -1]
assert batch.digests()[0] == sha256(b"region/blue").digest()
assert batch.chunks(1) == (b"region/", b"black")

index = batch.index()
assert index.count(b"region/bl") == index.count_tail(b"bl") == 2
assert index.ids(b"region/bl") == (1, 0)
```

[PrefixBatch](batches.py) takes a common head and an iterable of tails.
Choose one built-in type throughout, `str` or `bytes`. The batch takes an
immutable snapshot of the references. Iteration materializes complete rows.
`chunks(i)` lets a consumer accept two pieces instead.

* `find` returns the first literal position in each original row, including
  hits crossing the boundary. If the head contains the pattern, its first
  occurrence works for every row. Otherwise a crossing of a pattern of length
  `m` uses at most `m - 1` units on each side. A test on the last unit of the
  head often rules out all crossings.
* `digests` hashes the head once and copies the SHA-256 state for each tail.
  It returns the exact full-row digest as 32 bytes. Text uses strict UTF-8.
* `index` sorts tail references once. A prefix query becomes two binary searches.
  `ids` returns original indices in full lexical order, stable on ties.
  `count_tail` skips the head comparison when the caller already knows it matches.
* Positions and payload sizes use bytes for binary rows and Unicode code points
  for text. No normalization, case folding or grapheme segmentation is applied.

## Discover groups in existing documents

```python
from records import FactoredBatch

rows = ["section/fruit/a", "section/tree/oak", "section/fruit/b", "section/tree/elm"]
grouped = FactoredBatch(rows, min_prefix=8)
assert grouped.rows() == rows
assert grouped.find("tree") == [-1, 8, -1, 8]
assert grouped.stored_units < grouped.total_units
```

[The factorer](factor.py) sorts indices, locates common-prefix boundaries and
chooses where to store a head. It can assign a deeper head to a subset and
leave the others in a shallower group. The default `min_prefix=64` excludes
short heads. With `min_count=2` it maximizes logical payload saved by groups
of the form **one head plus one tail per member**. For `min_count=k` the
objective is the sum of `(group_size - k + 1) * head_length`. Values above
two penalize extra heads more heavily. The optimization excludes container
overhead and execution time.

Use `from records.factor import factor` to access the raw groups. Each
`(head, indices, tails)` reconstructs `rows[i] = head + tail` for the
corresponding index and tail. Each input index appears exactly once.
Releasing the original rows is essential if the aim is lower retained memory.
During discovery the input, sorted indices and output can coexist.

## Construct a repeated JSON record array

```python
from records import RecordPrefix, common_prefix, measure, plan, restore

layout = RecordPrefix([{"units": "ms"}], fields={"edition": 1}, scope="logs")
docs = [layout.build([{"value": n}]) for n in (8, 3, 8)]
assert layout.render([{"value": 8}]) == docs[0].body()
assert b"".join(docs[0].chunks()) == docs[0].body()
assert common_prefix(docs[0], docs[1]) == 1

order = plan(docs)
assert measure(docs, order).shared_items == 3
results = [docs[i].payload()["records"][-1]["value"] for i in order]
assert restore(results, order) == [8, 3, 8]
```

[RecordPrefix](prefixes.py) snapshots fixed fields and leading records once.
`render` produces contiguous bytes directly. `build` returns a snapshot with
two immutable chunks and ordering metadata. A snapshot shares the compiled
head even when that head has thousands of records. `body()` joins its chunks.
`payload()` returns a new decoded object. Both operations allocate.

The output matches the UTF-8 encoding of `json.dumps` with `ensure_ascii=False`,
`allow_nan=False` and `separators=(",", ":")`. Keys keep insertion order.
The named array, by default `records`, follows the fixed fields. Use built-in
JSON types, string keys, finite numbers and text encodable as UTF-8. The
combined array must contain at least one record, each a nonempty dictionary.
An empty fixed or variable part is fine. Input mutations after compilation
or construction do not alter a snapshot.

## Order independent rows

```python
from records import prefix_groups, prefix_plan

rows = ["area/rock", "site", "area/rose"]
assert prefix_plan(rows) == ([0, 2, 1], [0, 7, 0])
assert prefix_groups(rows, 4) == [[0, 2], [1]]
```

[Generic ordering](order.py) accepts indexable sequences of hashable items.
It requires equality and hashing without requiring an ordering on the items.
`prefix_plan` gives a permutation and the length of the common prefix with
each predecessor. `prefix_order` omits lengths, `ordered_lcp` measures a
given order, and `prefix_groups` groups equal prefixes up to a chosen depth.

Every distinct nonempty prefix occurring in `k` rows can contribute at most
`k - 1` adjacent pairs. A depth-first traversal puts all those rows together
at every depth, attaining every bound at once. Summing the bounds proves
optimality of the total adjacent common length.

For prepared JSON, `plan` groups documents by exact header and caller-supplied
scope. Scope stays local. Overlap across partitions counts as zero. The
default order maximizes common bytes and whole records within each window.
For one layout it sorts the encoded tails. For different layouts it sorts
tuples of encoded objects. Complete JSON objects cannot be strict byte
prefixes of one another, so every shared byte prefix still occupies one
interval. At an array ending the relative order of a closing bracket and
a comma can reverse, with each branch remaining contiguous. `mode="items"`
targets complete records alone.

Use `window=n` to keep each consecutive block of `n` inputs together.
Windows are optimized independently. `measure` also counts pairs across
window boundaries, so the overall score can fall with this constraint.
`common_bytes` can end inside a UTF-8 character or a JSON escape. Treat the
count as an overlap metric. Only reorder jobs that are independent.
Restoring a result list cannot undo side effects.

## Example measurements

One local CPython 3.15.3 run of `python3 -B bench.py --json` used 192 synthetic
binary rows, a 16,384-byte head, seed 17 and five trials. Times are median
microseconds per batch. The ratio divides baseline time by candidate time.
Numbers below 1 indicate a slowdown.

| Operation | Baseline µs | Candidate µs | Ratio |
| --- | ---: | ---: | ---: |
| Build flat bytes or keep shared parts | 76.44 | 9.61 | 7.96× |
| Find a value in the tails | 2,213.25 | 27.87 | 79.40× |
| Find a missing field | 1,638.54 | 26.70 | 61.36× |
| Find a match across the join | 1,590.88 | 47.40 | 33.56× |
| SHA-256 for every row | 2,021.92 | 104.05 | 19.43× |
| Count 32 whole prefixes against sorted data | 400.59 | 66.15 | 6.05× |
| Find a value with a four-byte head | 12.50 | 15.68 | 0.80× |
| Encode large JSON including one compile | 25,373.83 | 875.21 | 28.99× |
| Encode tiny JSON including one compile | 385.05 | 517.25 | 0.74× |

The search and hash baselines receive already materialized bytes. The count
baseline uses `bisect_left` with precomputed bounds. JSON compares a reused
standard encoder on complete preassembled objects with a compiled reference
section of 15,159 bytes or 19 bytes. A handwritten specialization for exactly
one valid new record and a preencoded nonempty head was faster still on the
large input at 407.88 µs. Warm validated `render` took 625.93 µs.
Sorting already assembled small JSON bodies was also faster than general
scope-aware planning at 27.96 versus 82.08 µs.

With freshly generated source parts, Python-tracked retained allocations were
3,160,957 bytes for flat rows and 31,686 bytes for the shared batch. Peak
allocations were 3,191,923 and 36,011 bytes respectively. The mixed-template
case separately reports the cost of discovering groups in complete rows.
Its peak can exceed flat storage. The JSON allocation comparison starts
from existing objects and retains either encoded bytes or prepared snapshots,
including one compiled head. Tiny snapshots can take more space than flat JSON.

[The benchmark](bench.py) checks equivalent outputs or the common ordering
objective before timing. It warms up each method, calibrates the loop count,
rotates execution order and releases results on each call. Data generation
and correctness checks stay outside timing. `--json` includes median wall
time, median absolute deviation, process CPU medians and loop counts.
`tracemalloc` runs separately with one response held live and measures
Python-tracked allocations, excluding untracked native memory. Use
`--no-memory` to skip it. Hardware, runtime, load, pattern, length and reuse
all affect the results. Vary `--rows`, `--prefix-bytes`, `--repeat` and
`--seed` to fit a workload.

[The checks](check.py) compare with direct concatenation, Python's native
substring and prefix operations, full SHA-256, compact JSON encoding, exhaustive
small permutations and an independent set-partition oracle. Fixtures are
generated locally by [workloads.py](workloads.py).
