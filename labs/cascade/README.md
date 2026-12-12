# Cascade

Cascade answers exact filters, projections, counts and integer sums on a static table of Python dictionaries. Build the indexes once and vary the query. Reuse a plan when the query itself stays fixed. Results preserve input order and contain fresh dictionaries.

Use Python 3.10 or newer. The package needs only the standard library. Run these commands from the directory containing this file.

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --sqlite
```

[The short report](SUMMARY.md) describes the strongest result and its costs. The last command adds an optional indexed in-memory SQLite comparison. The checks skip that comparison if Python was built without sqlite3.

## Start with five rows

```python
from cascade import Table

rows = [
    {"t": 1, "team": "west",  "active": True,  "amount": 7},
    {"t": 2, "team": "east",  "active": True,  "amount": 10},
    {"t": 2, "team": "west",  "active": False, "amount": -3},
    {"t": 3, "team": "east",  "active": True,  "amount": 5},
    {"t": 4, "team": "north", "active": True,  "amount": 8},
]
sales = Table(
    rows,
    schema={"t": int, "team": str, "active": bool, "amount": int},
    indexed=("team",),
    monotone=("t",),
    bitmap=("team", "active"),
    windows=(("team", "amount"),),
)
plan = sales.prepare_filter(
    where=[("team", "eq", "east"), ("active", "eq", True)],
    select=["t", "amount"],
    limit=8,
)
assert plan.execute() == [{"t": 2, "amount": 10}, {"t": 3, "amount": 5}]
assert list(plan.iter_rows()) == plan.execute()
assert sales.count(where=[("active", "eq", True), ("team", "ne", "east")]) == 2
assert sales.group("team", "amount", where=[("t", "ge", 2), ("t", "lt", 4)]) == [
    {"key": "east", "count": 2, "sum": 15},
    {"key": "west", "count": 1, "sum": -3},
]
```

`Table.filter(...)` is shorthand for `Table.prepare_filter(...).execute()`. The same relationship holds for `group` and `prepare_group`, and for `count` and `prepare_count`. Build a new table for changed data. Plans remain bound to their original snapshot. Preparing a plan fixes its predicates, columns and limits. Each execution starts a fresh traversal and computes the answer again.

## Query rules

- Supply an iterable of plain dictionaries. Each row must have exactly the declared fields, with nonempty string names. Use the built-in types directly. Subclasses are rejected. Each column has one exact type from `int`, `str` and `bool`. Nulls and floats are outside this contract. Native integers have Python precision. Boolean true and integer one belong to different column types.
- `where` is a list or tuple of triples combined with AND. An empty sequence includes every row. Use `eq` and `ne` on any column. Integer columns also admit `lt`, `le`, `gt` and `ge`. Operands must have the exact declared type. Strings compare by code point with no case folding or normalization.
- The default projection follows schema order. An explicit `select` names one or more distinct columns. An optional nonnegative `limit` takes the first matching rows. Zero gives an empty list after validation.
- `count(where=...)` returns a Python integer. It counts matches without creating a list of projected records.
- `group(group_by, sum_field=None, where=..., max_groups=None)` returns one record per distinct matching key in its first **matching** occurrence order. Omitting the sum field gives counts only. The optional sum field must be an integer column. Exceeding `max_groups` raises `TooManyGroups` without returning a partial answer.
- Invalid schemas, index specifications and query shapes are errors. Every predicate is checked even if an earlier predicate guarantees the empty result.

## Which index pays for itself?

All indexes are optional. Start with the ones relevant to frequently repeated queries.

| Option | Useful workload | Method |
| --- | --- | --- |
| `indexed=("team",)` | Equality on an identifier or a category | Store row positions per value and choose the shortest applicable posting within the row interval. A two-value column also supports inequality by looking up the other value. |
| `monotone=("t",)` | Time windows and ordered IDs | Verify each named integer column is independently nondecreasing. Bisect its values to restrict the row interval without sorting or rearranging any rows. |
| `ranged=("amount",)` | A narrow band in an unsorted integer column | Build a value-sorted index. Bisect to estimate its cardinality. For sparse ranges, restore ascending row positions before evaluating the remaining conditions. |
| `bitmap=("team", "active")` | Counts with several equality or inequality tests | Keep a bitmap per distinct value. Choose columns with at most 64 values each. The constructor rejects a 65th distinct value. |
| `windows=(("team", "amount"),)` | Repeated group totals over broad contiguous intervals | Store positions per group and exact cumulative sums. A sum window also supports counts. Use `("team", None)` when only counts are needed. |

For a half-open row interval `[a,b)`, each group's sorted positions have two insertion points `i` and `j`. Exactly `j-i` occurrences lie inside. If the prefix array starts with zero, subtracting `prefix[i]` from `prefix[j]` gives the exact window sum. The first position at index `i` determines the ordering of each nonempty group. When a short window contains fewer rows than the total distinct group count, the implementation scans only those positions. An indexed equality can also define a window. The planner requires zero unchecked conditions and proves that the distance between the first and last row plus one equals the number of distinct matching positions. If those positions contain gaps or any predicate still needs evaluating, the query uses ordered matching and direct aggregation.

The optional unsorted range index needs O(n log n) time to build and O(n) additional space. The planner considers a sparse sort only when the rank interval has at most one eighth as many entries as the competing candidate source. A small output limit can tighten this condition. Sorting k positions costs O(k log k) in the worst case. If the index offers little pruning, the ordinary predicate checks remain in the plan. The limit never discards candidates before all remaining conditions have passed.

A count can intersect required bitmaps, remove the union of forbidden values and count the remaining one bits inside a monotone row interval. A plan's `uses_bitmap` property identifies that path. If the residual tests include a field without a bitmap or a numeric inequality such as `lt`, the ordinary ordered matcher takes over. When an index resolves all predicates, the matcher can count positions without visiting each one. No result list is built.

For n rows and c distinct values, a bitmap column requires up to nc bits of logical payload plus integer and dictionary overhead. Byte buffers and integer masks can coexist during construction. A query involving p masks takes O(pn) bit work in the worst case, arranged in large native operations. This uses extra memory to accelerate repeated scans.

For callers with row offsets already in hand, `RangeGroups(rows, "team", "amount").aggregate(1, 4)` performs the same window computation directly. Import `RangeGroups` from the package or from `range_group` when running in this directory.

For n rows of d columns the validated snapshot needs O(nd) time and references. Each equality index, monotone index and grouped window adds O(n) space and expected build work under ordinary hashing. A narrow equality query visits its candidate rows until the required output is found. A monotone bound costs O(log n). With g global groups and h matching groups, a wide window takes O(g log(n+1) + h log(h+1)) work in the worst case. A short window of w rows takes O(w) expected work. These bounds treat individual integer operations and field comparisons as constant cost. Large integer sums, very long strings and many separate indexes increase storage and time.

## Run queries from JSON Lines

```sh
python3 -B query.py events.jsonl --allow filter --allow group < requests.jsonl
```

The two bundled requests produce the following lines.

```jsonl
[{"t":2,"amount":10},{"t":3,"amount":5}]
[{"key":"east","count":2,"sum":15},{"key":"west","count":1,"sum":-3}]
```

Use a trusted local snapshot file. Its first line declares `dataset`, `schema` and any optional indexes. The remaining lines contain one row per line. This interface supports `indexed`, `monotone`, `ranged` and `windows`. Scalar counts and bitmap configuration belong to the native Python interface. Use UTF-8. Declare types as `"int"`, `"str"` or `"bool"`. The dataset name must begin with an ASCII letter and then contain only ASCII letters, digits, dots, underscores or hyphens. Column names use ASCII letters, digits and underscores and cannot start with a digit. Both kinds of name have a 64-character maximum.

A request has exactly the four keys illustrated in [requests.jsonl](requests.jsonl). Set `protocol` to `"cascade.v1"` and `dataset` to the snapshot identifier. The operation in `tool` must be explicitly enabled. All arguments are required.

- `filter` takes `where`, `select` and `limit`.
- `group` takes `where`, `group_by` and `sum_field`. Pass JSON null for counts alone.

This optional interface accepts 1–32 columns, up to 16 predicates, integer magnitudes through 2⁵³−1, strings up to 512 Unicode scalar values and limits from 0 to 256. It rejects duplicate keys, floats, negative zero, unknown operations, missing fields, type mismatches and unpaired surrogates. Request lines have a 16,384-byte UTF-8 maximum excluding LF or CRLF. A result can contain at most 256 records and 65,536 compact UTF-8 JSON bytes. The integer bound also applies to final sums. A rejected request returns an error object on its own line. No partial result is emitted. A malformed snapshot stops the program before queries run.

In Python, `Cascade(..., enabled=("filter", "group"))` supplies the bounded adapter. `prepare(query_dict)` accepts the equivalent JSON-shaped dictionary and raises `ValueError` for an unsupported query. The wire byte limit applies only to text. `try_local(text, trusted=True)` returns a list on success and `None` on decline. An empty list is a valid answer. The operation list defaults to empty and the caller flag defaults to false. Both gates are application choices. Supply a snapshot containing only data the caller may read. These checks provide no per-user access control.

## Benchmark method

`bench.py` generates ordered timestamps with ties, signed amounts, active flags, uniform account IDs and 24 regions. The default has 12,000 rows and 48 queries of each kind. Roughly eight rows share an account. Every method must return identical ordered records and exact value types or an identical integer count before query timing.

| Query | Workload |
| --- | --- |
| lookup | Match account and active status, apply an amount floor, project two columns and stop at eight hits. Some accounts are absent. |
| interval | Select at most 12 active rows from a random short timestamp window. |
| band | Return at most eight active rows from a width-12 band of the 20,001 possible unsorted amounts. |
| totals | Sum all signed amounts by region over a window spanning 50–90% of the timeline. |
| counts | Count one active status inside a broad time window while excluding two regions. The exclusions sometimes coincide. |
| early | Stop after eight common matches near the start. This intentionally measures the cost of a case with little work to skip. |

The scan uses hand-written loops with early stops. Manual uses specialized active-account postings, timestamp bisection, an active-only sorted amount index, per-region prefix sums and sorted timestamps grouped by status and region. The count shortcut subtracts only distinct exclusions. It assumes valid rows and retains references to them. Table performs query validation, planning and execution, including output creation, on a resident snapshot. Prepared reuses one plan per query. SQLite uses an in-memory database with three partial covering indexes on active rows, indexes for region/time and status/time/region, and ordinary SQL grouped sums. Its fixture values and sums fit signed 64-bit arithmetic. Wide grouped windows favor precomputed prefixes. The specialized manual baseline uses the same algorithmic advantage.

Query times are medians of repeated batch averages, with implementation order rotated and fast batches repeated to improve timer resolution. The mixed measurement builds each implementation afresh and executes the whole query set once per repetition. It includes snapshot validation, copying and index construction where applicable. Input generation, imports, process start, JSON parsing, teardown and output printing are outside the timed intervals. `recover` estimates the number of queries of just one kind needed to amortize the entire Table build against a direct scan. It has no value when the table is slower.

```sh
python3 -B bench.py --rows 256 --queries 8 --repeat 5 --sqlite
python3 -B bench.py --rows 12000 --queries 48 --repeat 5 --seed 2026 --sqlite --json
```

Small tables, one-off queries and dense early matches often favor a plain loop. Hard-coded indexes can also beat the general planner. Recheck on the actual distribution and query mix before committing memory to an index.

## One measured run

The [full timing record](sample.json) was produced by the second command above with CPython 3.15.3 and SQLite 3.55.0. Each entry below is in microseconds per query. Each workload uses 48 requests and five timed repeats.

| Workload | Direct scan | Manual | Table | SQLite | Prepared | Scan / Table |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| lookup | 663.40 | 1.65 | 20.91 | 20.77 | 5.26 | 31.72× |
| interval | 273.86 | 3.79 | 13.74 | 31.60 | 5.51 | 19.93× |
| band | 543.12 | 5.83 | 15.88 | 21.83 | 3.25 | 34.21× |
| totals | 1,369.01 | 18.18 | 26.62 | 1,196.49 | 20.51 | 51.43× |
| counts | 1,212.95 | 1.75 | 8.24 | 470.90 | 5.18 | 147.21× |
| early | 2.08 | 1.92 | 11.24 | 19.06 | 4.69 | 0.19× |

Median build time was 10.49 ms for Manual, 25.85 ms for Table and 54.57 ms for SQLite. The fresh 288-query mixed run took 179.43 ms for direct scans, 13.12 ms for Manual, 31.84 ms for Table and 145.86 ms for SQLite. The 5.64× mixed scan-to-Table ratio includes one build. Table's five mixed measurements ranged from 30.14 to 38.49 ms. These are local wall-clock observations on synthetic data. Timing varies with load. The fastest method here was the specialized implementation with all query shapes known in advance.

## Independent checks

`check.py` compares index combinations with independent ordered scans, including tied bounds, negative and very large integers, long conjunctions, empty intersections, mutation after preparation, group caps, malformed requests and repeated plan executions. Component checks cover early iterator stopping, exact order and aggregate limits. The benchmark also validates its own fixture outputs.

The implementation, benchmark and generated fixtures are original. The algorithms use ordinary sorted postings, binary search and cumulative sums. No external datasets or services are needed.
