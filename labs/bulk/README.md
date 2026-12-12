# Bulk filtering and exact scoring

[Performance summary and native reproduction](SUMMARY.md) · [Correctness arguments](DESIGN.md)

Use this package to answer many questions about the same records. It handles categorical filters, signed integer ranges, Boolean thresholds with missing values, and exact weighted totals. The main implementation runs on Python 3.10 or later with the standard library.

For **48 changing rules and broad ranges on 8,192 rows**, the sorted bit planes took **994 µs** per batch after indexing. The same answers took 8,248 µs using binary search and packed row scans, or 1,593 µs using sorted bitsets with a conventional threshold recurrence. These are speedups of **8.30× and 1.60×**. Building an index matters. The first batch including construction was essentially even with the sorted row scan. Binary search won the highly selective case. See [timings](bench.tsv) and [benchmark conditions](#measurements).

## Try it

From this directory, run

~~~sh
python3 -B check.py
python3 -B score.py examples/rows.jsonl examples/plan.json --pretty
python3 -B bench.py
python3 -B bench_facets.py
~~~

The [example records](examples/rows.jsonl) are six batches of goods. The [plan](examples/plan.json) asks which batches satisfy at least two of three checks. Three pass, two fail and one has insufficient information. Counting units instead of batches gives **10 passing, 7 failing and 5 unknown**. [Expected output](examples/expected.json) includes the two filtered cohorts and two more rules.

The command accepts UTF-8 JSON Lines or `-` for standard input. In a plan, `fields` are categories, `numbers` are signed integer columns, and `metrics` are Boolean or null. An optional `weight` names a required nonnegative integer column. Omitting it gives every row weight one. The output contains exact integers for both counts and weight sums. Every cohort is scored against every rule.

| Plan item | Meaning |
|---|---|
| `where` | All named fields must match. An array of alternatives means any of its values |
| `exclude` | Drop a record if any named exclusion matches |
| `ranges` | Every range is inclusive. A null bound is open. Missing values fail a range |
| Metric name | Read a Boolean column. Missing values remain unknown |
| `{"not":"label_ok"}` | Swap true and false, leaving unknown unchanged |
| `{"at_least":2,"of":[...]}` | Count true votes. Fail only if even counting every unknown as true would miss the threshold |

A missing category key equals a null value. Strings, integers and Booleans are distinct, including `false` and `0`. Ranges and weights require integers. Repeating the same subexpression gives it another vote. Nested formulas use three-valued semantics, so even `x OR NOT x` is unknown if x is unknown.

## Python use

From the directory containing `bulk/`, this example uses the same records.

~~~python
import json
from pathlib import Path
from bulk import Ballot, Bulk, Facets, Windows

path = Path("bulk/examples/rows.jsonl")
rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
flags = ["size_ok", "color_ok", "label_ok"]
db = Bulk.from_rows(rows, fields=["zone", "kind"], numbers=["delta"],
                    metrics=flags, weight="units")

votes = Ballot(db.metric(name) for name in flags)
majority = votes.at_least(2)
east = db.select({"zone": "east"})
report = db.summarize(majority, east)
assert report.rows == (1, 0, 1)
assert report.weight == (8, 0, 5)

window = Windows(rows, order="delta", metrics=flags, partition="zone",
                 tag="kind", weight="units")
result = window.query(2, partition="east", low=-3, high=0)
assert result == report
assert window.freeze(2).query(partition="east") == report

facets = Facets(rows, fields=flags, weight="units")
assert facets.where({"size_ok": True, "color_ok": True}) == (3, 10)
assert facets.split("label_ok").weight == (5, 4, 13)
~~~

### Which index fits the workload?

| Workload | Starting point | Main tradeoff |
|---|---|---|
| Flexible combinations of fields and tests | [Bulk, Ballot and Numbers](cohorts.py) | One bit per row per plane. Reuse the packed columns across queries |
| A categorical partition and one ordered interval | [Windows](windows.py) | Sort once. Directly scan short intervals and use per-partition bit planes for long intervals |
| The same threshold on many intervals | `Windows.freeze(k, columns)` | Additional prefix totals make future queries logarithmic in the partition size |
| Many wildcard filters on a few Boolean fields | [Facets](facets.py) | Constant work per validated mask pair after building a table of 3^d entries for d fields |
| Paired Boolean comparisons | [Pairwise](pairwise/README.md) | Exploit shared missingness. All nine joint outcomes are reported |
| Weighted ranking, stable ties and score cutoffs | [Top-k](topk/README.md) | Score many Boolean records in parallel with integer arithmetic |
| Many conjunctions and weighted sums | [Optional C++17 scan](native/README.md) | One native call per batch. Includes a Python fallback and exact bounds on native sums |

`Bulk` stores bit i for input record i, least significant bit first. `match(field, value)`, `select(...)`, `number(name).ge(low)` and `number(name).between(low, high)` return integer masks. Combine them with bitwise operations. Use `db.universe ^ mask` to take a complement within the data. `positions(mask)` yields selected indices in increasing order. All operands should refer to the same record order.

`Vote(n, yes, no)` holds disjoint true and false masks. The remaining rows are unknown. Use `&`, `|` and `~` for three-valued logic. `Ballot` retains per-record counts for a nonempty group of votes, so different values of k can reuse the same sums. `summarize_many({"rule": vote}, {"group": mask})` returns a nested mapping of reports. The `rows` and `weight` triples are always ordered yes, no, unknown. Numeric columns expose `total(mask)`, the exact sum of known values.

`Windows` builds a separate sorted index and returns aggregates directly. It omits rows with missing order values. A query can specify `columns` as distinct names, or as an integer with bit j selecting the j-th metric from the constructor. A missing partition argument selects the null partition when partitioning is enabled. Use `exclude=[...]` to skip tag values. The direct scan cutoff is 96 by default. It can be overridden in the constructor. Below this cutoff the dense index is unnecessary. A frozen index is useful when the threshold and columns stay fixed.

`Facets.query(yes, no)` takes disjoint masks over **fields** in the declared order. An unset field in both masks is unrestricted. A null field satisfies neither a required true nor a required false. `split(name, yes, no)` breaks the matching records down by the named column, including missing values. For already encoded inputs use `from_codes(fields, triples)` with one true mask, false mask and weight per record, or `from_histogram(fields, bins)` with one count and sum per exact ternary bin. Input trits 0, 1, 2 mean unknown, false and true. In the output of `all()`, trit 0 instead means wildcard. The first field is least significant. The default limit is 59,049 bins, or ten Boolean fields. A caller can change `max_cells`. Storage and build cost grow exponentially with the number of fields.

## Measurements

[bench.py](bench.py) generates the same small synthetic records for every implementation. Four zones and eight tags are sampled independently. Each row has a signed 16-bit order key, an 8-bit nonnegative weight and twelve Boolean fields with independent gaps. Each changing rule selects five to twelve fields and a threshold. Each query selects one zone and excludes one tag. The broad intervals straddle zero. The narrow intervals select a particular observed order value. The fixed case uses seven of twelve as its threshold and permits a dedicated prefix-sum index.

All numbers below are median process CPU microseconds on one arm64 machine running CPython 3.15.3. The [recorded run](bench.tsv) used five timed trials after one warm-up, rotating implementation order and checking identical answers. The input records are already parsed. Building, including sorting, is timed separately. The last column adds the two medians as an estimate of one batch starting from records. It is not a separately measured latency.

| Workload | Implementation | Build | 48 queries | Build + batch |
|---|---|---:|---:|---:|
| Broad | Bucket scan using packed row popcounts | 13,659 | 12,401 | 26,060 |
| Broad | Sorted range and packed row scan | 15,950 | 8,248 | 24,198 |
| Broad | Sorted bitsets and threshold DP | 29,109 | 1,593 | 30,702 |
| Broad | General Bulk index | 31,529 | 3,086 | 34,615 |
| Broad | Windows | 23,269 | 994 | 24,263 |
| Narrow | Sorted range and packed row scan | 15,950 | 75 | 16,025 |
| Narrow | Windows | 23,269 | 151 | 23,420 |
| Fixed | Specialized prefix sums | 21,495 | 120 | 21,615 |
| Fixed | Frozen Windows | 30,435 | 188 | 30,623 |

For broad queries the measured build premium over the ordered scan is 7,319 µs, and the warm saving per 48 queries is 7,254 µs. This puts break-even slightly beyond one batch. The first individual broad query took 819 µs as a direct scan. The prepared Windows query took 17 µs, with a 23,269 µs build. For just that one request, scan directly. On prepacked Boolean columns alone, carry-save threshold evaluation took 1,085 µs for 48 rules versus 1,833 µs with the ordinary bitset recurrence. Processor, Python version, data distribution and concurrent load affect these numbers. In a [second run](repeat.tsv), the broad Windows batch took 1,587 µs versus 15,033 for the ordered scan and 2,597 for sorted bitsets. The first-run estimate of near parity including setup changed to a win in that run.

[bench_facets.py](bench_facets.py) measures a separate workload of positive, negative and unrestricted predicates. It compares the packed ternary transform, a scalar transform, a slicing implementation and a bitset method caching all positive and all negative subset intersections separately. For ten columns the packed transform took 10.84 ms against 28.05 ms for slicing. In the [eight-column query experiment](facets.tsv), starting with 8,192 encoded records, preparing and answering 2,048 queries took an estimated 11.26 ms with the packed cube, 12.22 ms with slicing, and 17.01 ms with the two subset indexes. With only 48 queries the smaller subset indexes won, at 2.53 ms versus 9.37 ms for the packed cube. Transform rows in the timing log measure a single integer total per bin. Score rows include both count and weight.

## Verification and limits

The [design notes](DESIGN.md) give invariants and cost bounds. [check.py](check.py) tests all ternary truth assignments up to seven inputs, arbitrary-width signed totals, category type distinctions, incomplete records, threshold and interval boundaries, weighted reports, and agreement with independent row-by-row results. It checks the timing baselines too. Run `python3 -B check.py --extras` to include the independent pairwise and ranking suites. The [native guide](native/README.md) has its own build and test commands.

The indexes are snapshots. Build a new one after source rows change. Use a scan for a one-off small request. Prefer an ordered index for a few very selective intervals. Keep only the categorical and Boolean fields actually needed. Integer operations scale with the number and size of packed words, and large numeric bit widths increase memory use. Rows are loaded into memory. No accelerator requires a network connection.
