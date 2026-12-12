# Cascade

Cascade answers exact filters, projections, counts and integer sums on a static table of Python dictionaries. Build the indexes once and vary the query. Reuse a plan when the query itself stays fixed. Results preserve input order and contain fresh dictionaries.

Use Python 3.10 or newer. The package needs only the standard library. Run these commands from the directory containing this file.

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --sqlite
```

The last command adds an optional indexed in-memory SQLite comparison. The checks skip that comparison if Python was built without sqlite3.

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
    windows=(("team", "amount"),),
)
plan = sales.prepare_filter(
    where=[("team", "eq", "east"), ("active", "eq", True)],
    select=["t", "amount"],
    limit=8,
)
assert plan.execute() == [{"t": 2, "amount": 10}, {"t": 3, "amount": 5}]
assert list(plan.iter_rows()) == plan.execute()
assert sales.group("team", "amount", where=[("t", "ge", 2), ("t", "lt", 4)]) == [
    {"key": "east", "count": 2, "sum": 15},
    {"key": "west", "count": 1, "sum": -3},
]
```

`Table.filter(...)` is shorthand for `Table.prepare_filter(...).execute()`. The same relationship holds for `group` and `prepare_group`. Build a new table for changed data. Plans remain bound to their original snapshot. Preparing a plan fixes its predicates, columns and limits. Each execution starts a fresh traversal and computes the answer again.

## Query rules

- Supply an iterable of plain dictionaries. Each row must have exactly the declared fields, with nonempty string names. Each column has one exact type from `int`, `str` and `bool`. Nulls and floats are outside this contract. Native integers have Python precision. Boolean true and integer one belong to different column types.
- `where` is a list or tuple of triples combined with AND. An empty sequence includes every row. Use `eq` and `ne` on any column. Integer columns also admit `lt`, `le`, `gt` and `ge`. Operands must have the exact declared type. Strings compare by code point with no case folding or normalization.
- The default projection follows schema order. An explicit `select` names one or more distinct columns. An optional nonnegative `limit` takes the first matching rows. Zero gives an empty list after validation.
- `group(group_by, sum_field=None, where=..., max_groups=None)` returns one record per distinct matching key in its first **matching** occurrence order. Omitting the sum field gives counts only. The optional sum field must be an integer column. Exceeding `max_groups` raises `TooManyGroups` without returning a partial answer.
- Invalid schemas, index specifications and query shapes are errors. Every predicate is checked even if an earlier predicate guarantees the empty result.

## Which index pays for itself?

All indexes are optional. Start with the ones relevant to frequently repeated queries.

| Option | Useful workload | Method |
| --- | --- | --- |
| `indexed=("team",)` | Equality on an identifier or a category | Store row positions per value and choose the shortest applicable posting within the row interval. A two-value column also supports inequality by looking up the other value. |
| `monotone=("t",)` | Time windows and ordered IDs | Verify each named integer column is independently nondecreasing. Bisect its values to restrict the row interval without sorting or rearranging any rows. |
| `windows=(("team", "amount"),)` | Repeated group totals over broad contiguous intervals | Store positions per group and exact cumulative sums. Use `("team", None)` for counts alone. |

For a half-open row interval `[a,b)`, each group's sorted positions have two insertion points `i` and `j`. Exactly `j-i` occurrences lie inside. If the prefix array starts with zero, subtracting `prefix[i]` from `prefix[j]` gives the exact window sum. The first position at index `i` determines the ordering of each nonempty group. When a short window contains fewer rows than the total distinct group count, the implementation scans only those positions. Filters that can leave holes in a window use ordered matching and direct aggregation.

For callers with row offsets already in hand, `RangeGroups(rows, "team", "amount").aggregate(1, 4)` performs the same window computation directly. Import `RangeGroups` from the package or from `range_group` when running in this directory.

For n rows of d columns the validated snapshot needs O(nd) time and references. Each equality index, monotone index and grouped window adds O(n) space and expected build work under ordinary hashing. A narrow equality query visits its candidate rows until the required output is found. A monotone bound costs O(log n). With g global groups and h matching groups, a wide window takes O(g log(n+1) + h log(h+1)) work in the worst case. A short window of w rows takes O(w) expected work. These bounds treat individual integer operations and field comparisons as constant cost. Large integer sums, very long strings and many separate indexes increase storage and time.

## Benchmark method

`bench.py` generates ordered timestamps with ties, signed amounts, active flags, uniform account IDs and 24 regions. The default has 12,000 rows and 48 queries of each kind. Roughly eight rows share an account. Every method must return identical ordered records and exact value types before the timer runs.

| Query | Workload |
| --- | --- |
| lookup | Match account and active status, apply an amount floor, project two columns and stop at eight hits. Some accounts are absent. |
| interval | Select at most 12 active rows from a random short timestamp window. |
| totals | Sum all signed amounts by region over a window spanning 50–90% of the timeline. |
| early | Stop after eight common matches near the start. This intentionally measures the cost of a case with little work to skip. |

The scan uses hand-written loops with early stops. Manual uses specialized active-account postings, timestamp bisection and per-region prefix sums. It assumes valid rows and retains references to them. Table performs query validation, planning and execution, including output creation, on a resident snapshot. Prepared reuses one plan per query. SQLite uses an in-memory database with two partial covering indexes on active rows, a region/time index and ordinary SQL grouped sums. Its fixture values and sums fit signed 64-bit arithmetic. Wide grouped windows favor precomputed prefixes. The specialized manual baseline uses the same algorithmic advantage.

Query times are medians of repeated batch averages, with implementation order rotated and fast batches repeated to improve timer resolution. The mixed measurement builds each implementation afresh and executes the whole query set once per repetition. It includes snapshot validation, copying and index construction where applicable. Input generation, imports, process start, JSON parsing, teardown and output printing are outside the timed intervals. `recover` estimates the number of queries of just one kind needed to amortize the entire Table build against a direct scan. It has no value when the table is slower.

```sh
python3 -B bench.py --rows 256 --queries 8 --repeat 5 --sqlite
python3 -B bench.py --rows 12000 --queries 48 --repeat 5 --seed 2026 --sqlite --json
```

Small tables, one-off queries and dense early matches often favor a plain loop. Hard-coded indexes can also beat the general planner. Recheck on the actual distribution and query mix before committing memory to an index.

## Independent checks

`check.py` compares index combinations with independent ordered scans, including tied bounds, negative and very large integers, long conjunctions, empty intersections, mutation after preparation, group caps, malformed requests and repeated plan executions. Component checks cover early iterator stopping, exact order and aggregate limits. The benchmark also validates its own fixture outputs.

The implementation, benchmark and generated fixtures are original. The algorithms use ordinary sorted postings, binary search and cumulative sums. No external datasets or services are needed.
