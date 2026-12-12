# Shared prefixes for documents and repeated records

Store common text or bytes once, search every complete document, compute
checksums, and assemble compact JSON with a fixed reference section. All code
runs locally with the Python 3.10+ standard library.

Read [the measured search comparison](SUMMARY.md) for a short overview.
Use **PrefixBatch** when your application already has a template and variable
tails. Use **FactoredBatch** to find groups in existing rows when you can reuse
the result. For a single search over short, separate strings, start with
Python's built-in `find`.

## Run the checks and benchmarks

Run these commands in this directory. No installation or input files are needed.

```sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B bench.py --rows 192 --prefix-bytes 16384 --seed 17 --repeat 9 --json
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
  head often rules out all crossings. A unique possible split needs one
  check in the head and a prefix test per tail. For a potential crossing
  with at least 16 tails and 4,096 pattern units, [the long-pattern
  algorithm](crossings.py) computes arithmetic progressions of all possible
  splits. It uses bounded searches within each group and handles periodic
  matches without building a long bridge per row. These thresholds are
  performance choices. All paths implement the same literal search.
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
The group count includes a fallback with an empty head if any rows remain
unmatched. Check the stored payload size to see whether factoring helped.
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

One local CPython 3.15.3 run of the nine-trial command above used 192 synthetic
binary rows, a 16,384-byte head and seed 17. Times are median
microseconds per batch. The ratio divides baseline time by candidate time.
Numbers below 1 indicate a slowdown.

| Operation | Baseline µs | Candidate µs | Ratio |
| --- | ---: | ---: | ---: |
| Build flat bytes or keep shared parts | 158.78 | 14.56 | 10.90× |
| Find a value in the tails | 2,667.92 | 38.74 | 68.87× |
| Find a missing field | 1,972.54 | 32.46 | 60.77× |
| Find a short match across the join | 2,001.54 | 26.54 | 75.41× |
| Find a periodic 8,192-byte match across the join | 7,237.54 | 192.55 | 37.59× |
| SHA-256 for every row | 2,523.25 | 140.79 | 17.92× |
| Count 32 whole prefixes against sorted data | 487.76 | 80.62 | 6.05× |
| Discover four groups and search once | 2,744.75 | 1,094.94 | 2.51× |
| Order mixed rows and compute adjacent lengths | 2,314.83 | 432.34 | 5.35× |
| Find a value with a four-byte head | 19.36 | 23.74 | 0.82× |
| Encode large JSON including one compile | 24,905.08 | 1,003.71 | 24.81× |
| Encode tiny JSON including one compile | 329.99 | 410.38 | 0.80× |

The flat search and hash baselines receive already materialized bytes.
The `shared_bridge` control knows the same common header, scans it once
and searches each tail prefixed by the last `m - 1` header units. It took
58.68 µs for the tail search and 2,590.08 µs for the long periodic case.
Relative to this stronger control the respective gains were **1.51× and
13.45×**. For an early hit in the header the control won at 0.71 versus
0.83 µs. The periodic pattern deliberately stresses overlapping matches.

The count baseline uses `bisect_left` with precomputed bounds. The ordering
baseline uses native sorting followed by the same adjacent comparison
routine exposed by the library. In the mixed case, discovery alone took
1,003.54 µs and a subsequent search took 101.47 µs. The benchmark estimates
payback as setup time divided by the per-search time saved, rounded up when
both payload and time savings are positive. Timings for separate operations
can differ from a single combined pass.

JSON compares a reused
standard encoder on complete preassembled objects with a compiled reference
section of 15,159 bytes or 19 bytes. A handwritten specialization for exactly
one valid new record and a preencoded nonempty head was faster still on the
large input at 417.61 µs. Warm validated `render` took 559.06 µs.
Sorting already assembled small JSON bodies was also faster than general
scope-aware planning at 27.47 versus 79.55 µs.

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
