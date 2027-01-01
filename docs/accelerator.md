# One accelerator for repeated work

A store receives a list of product IDs and fresh warehouse counts. It needs the two best stocked positions after every update. Counts change more often than the list. The following program shares calculations for duplicate products, watches which fields were read, shares the conversion to boxes and updates a ranking. It does all four in one call.

~~~python
from speedups.accelerator import Accelerator

engine = Accelerator(verify=True)
orders = ("oak", "pine", "maple", "oak", "pine", "maple")
stock = {"oak": 91, "pine": 60, "maple": 72, "other": 10}
leaders = (engine.watch(lambda name, read: read(name), stock)
                 .then(lambda units: units // 10)
                 .top(2))

assert leaders.apply(orders) == (0, 3)
assert leaders.stats.evaluations == 3
assert leaders.apply(orders, {"other": 20}) == (0, 3)
assert leaders.stats.evaluations == 0
assert leaders.apply(orders, {"maple": 132}) == (2, 5)
assert leaders.stats.evaluations == 1
~~~

Run `python3 -B -m examples.accelerator` in a source checkout to see [a branch change](../examples/accelerator.py) where a product switches warehouses. The old warehouse stops affecting that product. The output remains ordered by position even when two requests refer to the same item.

Run [the command-line demo](command-line.md) with `python3 -m speedups demo` after installation. Use `python3 -m speedups compare` for a local example of choosing between the original code and an accelerator.

## Choose an operation

| Work you have | Start here | What can be reused |
| --- | --- | --- |
| Order by columns, callbacks or both | `engine.rank_columns(rows, 0, 1, limit=k)` | [Use the size of the requested prefix](columns.md) |
| Sum an integer formula with quadratic conditions | `engine.conditional_sum(source, params)` | [Conditional sums](conditional.md) |
| Run a trusted function containing an integer loop | `engine.run_loop(function, *args, **kwargs)` | [Ordinary loops](loops.md) |
| Choose a calculation from a short sum | `engine.sum_formula(source, params)` | [Formula reader](formula.md) |
| Total a grid clipped by linear limits | `engine.grid_sum(width, height, rules, coefficients)` | [Grid totals](grid.md) |
| Compare two rounded schedules | `engine.paired_sum(n, left, relation, right, yes, no)` | [Paired charges](paired.md) |
| Charge by time and rounded quantity | `engine.tiered_sum(n, a, b, d, expr)` | [Tiered charges](tiered.md) |
| Sum an existing expression tree | `engine.piecewise_sum(n, expr)` | [Expression inputs](conditional.md) |
| Count time at each load across overlapping events | `engine.load_histogram(horizon, events)` | [Load durations](conditional.md) |
| Follow deterministic routes and total signed costs | `engine.walk(nxt, cost, queries)` | [Weighted walks](walk.md) |
| Sum over nested integer ranges | `engine.range_sum(source, params)` | [Polynomial sums](range-sums.md) |
| Advance a repeating schedule with exact integer updates | `engine.advance(state, schedule, ticks)` | [Repeated updates](periodic.md) |
| Sum a comprehension of table rows | `engine.sum_query(source, data)` | [Queries and exact integer formulas](sums.md) |
| Count choices and sum their values by label | `engine.grouped_totals(tables, edges, group, expr)` | [Group and filter without listing every match](sums.md) |
| Multiply weights on a tree of equalities | `engine.join_totals(tables, edges, group)` | [Python and SQLite](sums.md) |
| Stable two-key order or its first k rows | `engine.rank_once(rows, primary, secondary, limit=k)` | [Skip tie-breakers outside the answer](order.md) |
| One batch of independent function calls | `map_once(fn, items)` | [Duplicate work within this batch](first.md) |
| A ready job of integer batches | `engine.first_integers(score, post, payload)` | [Computed scores and field reads in one job](first-integers.md) |
| One calculation and sample streams | `program.streams().tune(samples)` | [A choice among built-in implementations](streams.md) |
| Several ways to do the same job | `engine.tune(reference, alternatives, samples)` | [A measured choice for each input group](tuning.md) |
| A saved set of choices | `engine.restore(reference, alternatives, data, revision=...)` | [Selected method names for each group](tuning.md#save-a-choice-for-a-future-run) |
| A batch of independent items | `engine.map(fn)` | A repeated item or a whole batch |
| Computations over editable fields | `engine.watch(fn, initial)` | Answers whose actual reads are unchanged |
| A later pure transformation | `program.then(fn)` | Equal intermediate inputs from different items |
| Two stages using plain integers | `engine.integers(score, post, initial, k)` | [Specialized Python or native execution](integers.md) |
| An existing two-stage integer plan | `program.as_integers().emit(names)` | [Specialized calculation and a complete encoded reply](integer-output.md) |
| A dense integer range or all 256 byte codes | `program.table(size)` or `program.bytes()` | [A complete lookup or translation table](tables.md) |
| A complete JSON response | `program.emit(names)` | [Final encoded output and row fragments](accelerated-output.md) |
| The best positions | `program.top(k)` | [An ordered set of candidates](ranking.md) during local edits |
| Direct score updates | `engine.rank(initial, k)` | Stored scores and leading IDs without callbacks |
| Ordered records with explicit edits | `engine.edits(project, merge, identity)` | [Unchanged projections and ordered aggregates](accelerated-edits.md) |
| Complete byte documents | `engine.documents(scan, merge)` | [Summary fragments and later transformations](accelerated-documents.md) |
| A weighted state machine | `engine.scan(table, weights)` | [Unaffected regions of a byte scan](scan.md) |
| Text or bytes and a trusted pattern | `engine.search(pattern)` | [Compiled expressions and immutable matches](accelerated-search.md) |
| A known word list | `engine.words(vocabulary, k)` | [Word counts and rankings](words.md) outside the edited region |
| Text or byte revisions | `engine.bounds(old, new)` | [Equal prefix and suffix](fastdiff.md) for planning an edit |
| Explicit nodes or conditional queries | `engine.graph()` or `engine.queries(initial, count, fn)` | [Graph nodes](graph.md) or [nested answers](nested.md) affected by edits |

Other adapters expose [range statistics](ranges.md) with `engine.ranges(samples)`, [overlap queries](intervals.md) with `engine.intervals(pairs)`, [asynchronous load sharing](flight.md) with `engine.fetch(loader)`, [file path checks](pathindex.md) with `engine.paths(root)`, [counting bytes](bytepair.md) with `engine.byte_pair(first, second)` and [adaptive index preparation](../benchmarks/queries/README.md) with `engine.prepare(direct, build, prepared, build_cost=cost, quote=quote)`. They keep the underlying APIs and their own safety and lifecycle requirements. Use stable paths for offline analysis only.

The engine holds configuration. Each returned object owns an independent stream. No process-wide result cache, background worker, network service or external dependency is required. Importing the accelerator loads the other engines only when needed.

## Map, watch, transform and rank

`engine.map(fn)` calls `fn(item)`. In a watched program, `fn(item, read)` can call `read("field")` zero or more times. Call the reader positionally inside this computation. It must be the only way of observing varying state. An absent field raises `KeyError`. A tracked computation that handles this exception is also invalidated when the field first appears.

`apply(items, changes)` accepts a plain tuple of items. Omit changes for a map. A watch accepts an optional plain dictionary of absolute replacements and additions, all effective before the batch. Field names are plain strings. The initial dictionary is copied. The empty batch can commit field changes. Calling the program directly is equivalent to calling its `apply` method.

`then` can be repeated. Each stage consumes one value and returns one value. An optional terminal `top(k)` requires positive integer k, at least k items and plain integer final scores of any size. It returns the highest-scoring position IDs, in decreasing score order. Ties favor smaller positions. Without this operation the result is a tuple of final values in input order. Earlier replies remain usable.

Each derived program starts independently from a copy of its parent's current field state with empty caches. `fields` exposes a copy of committed values. `clear()` drops derived work and counters, preserving fields. `reset()` also restores the fields at construction. On a callback or verification failure, changes do not commit. The program may discard derived state and rebuild it on the next call. Use one caller at a time per program. There is no thread synchronization.

### Equality and purity

Use ordinary immutable values. The built-in value model covers exact int, bool, bytes, str, float, complex, None and tuples of supported values. Numeric types are distinct. Floating-point keys include the bits of each component, including signed zero. No object identity, mutable results, side effects, time, ambient settings or hidden data may affect a computation. Reuse can skip calls and change their order. Use total, deterministic functions. Exceptions should signal invalid data or a failed calculation.

To work with records, pass a pure projection to `map`, `watch` or `then` using `key=`. Equal projected keys must imply interchangeable callback results for **every** field state. The item itself goes to the callback. Do not change an item during a batch. Intermediate values without a projection, all field values and any outputs checked by verification must follow the value model.

~~~python
from speedups.accelerator import Accelerator

by_price = Accelerator(strategy="reuse", verify=True).map(
    lambda row: row["cents"] // 100, key=lambda row: row["cents"]
)
assert by_price(({"cents": 131}, {"cents": 131}, {"cents": 501})) == (1, 1, 5)
assert by_price.stats.evaluations == 2
~~~

## What changes between modes

`Accelerator(strategy="auto", capacity=4096, verify=False)` is the default. A batch can use one of five routes.

* `direct` calls every stage at every position. This can also seed reuse for a later map.
* `batch` computes each distinct input within this request, without requiring an index for the next one.
* `reuse` consults the cross-request tables and computes missing entries. A hit at the first stage bypasses all later stages.
* `patch` updates just the affected positions of a stable request. For a ranking, only effective changes go to the index.
* `replay` returns the previous immutable answer when the request is equivalent and no effective change can affect it.

A tracked entry records every field read, including branch selectors. If all these fields retain their values, determinism forces the same next read after each previous read. The entire computation must therefore agree. On the first change to a recorded field, the index removes the entry and all its subscriptions. Recomputing installs the new dependency set even if its final value is unchanged. A direct watched batch has no such proof, so repeating it after any effective change requires fresh work.

The selector considers duplicates, surviving entries, the fraction of fields changed and recent misses. These influence the cost of the route. Each actual cache hit still requires equality and current dependencies. A bad prediction can cost more than recomputing. Stable keys help most when work per miss is substantial. Measure short jobs, cheap callbacks, heavy churn and large result tuples against your existing approach.

Use `strategy="direct"` to disable batch reuse or `"reuse"` to bypass the batch cost heuristic. Capacity zero also disables program caching. Capacity counts distinct source keys, entries per later stage and positions in the retained frame separately. It is a per-table bound, not a byte budget. Fields, read sets, large values and temporary within-batch tables can take additional memory. The ranking index stores up to one score per position. The optional `verify=True` reruns a fresh direct calculation and checks the complete observable answer on every batch. This can expose a wrong projection on a given input. It cannot prove that a projection will work in every future state.

`program.stats` describes the last successful batch. It gives input count, actual first-stage calls, aggregate downstream calls, route, changed fields, invalidated entries, resident source entries and read edges. Verification calls are excluded. Work counts and wall-clock speed are separate measurements.

Search, document summaries and state machines also accept the shared mode and verification settings as described in their individual guides. Search uses capacity for retained documents. The ordered edit engine uses capacity for repeated projection keys and keeps the current sequence independently. The scanner manages its own tree and the summary adapter retains the prior document. The explicitly chosen data structures for graphs, queries, ranking, bounds and words follow their own contracts. They do not receive the batch heuristics or verification setting.

## Optional native code

~~~python
from speedups.accelerator import Accelerator

paths = Accelerator.build("local-build")
native = Accelerator.from_native(*paths, verify=True)
assert native.bounds(b"bat", b"cat") == (0, 1, 0, 1)
assert native.words_from_first(b"red blue red", 1).apply(b"blue blue") == (0,)
~~~

Only load binaries you trust, compiled for the current platform and interpreter. See [build requirements](fastwords.md). This optional pair accelerates edit detection, ordered ranking and the combined word tracker. The program also uses the supplied ranking engine for indexed `top` updates. User-defined Python callbacks remain Python calls. To build the [full set of seven optional engines](integers.md), use `Accelerator.build_all(directory)`. Include build, loading and initialization costs when they matter to your application.
