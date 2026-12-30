# Select a stable prefix by column number

A delivery list contains priority, street and an opaque identifier. Take the two earliest deliveries by priority, then by street, ignoring case. The street at priority one needs no comparison. The two entries at priority two compete for the remaining place.

```python
from speedups.accelerator import Accelerator

rows = ((2, "Oak", 17), (1, "Elm", 8), (2, "ash", 90), (2, "ASH", 23))
engine = Accelerator()
top = engine.rank_columns(rows, 0, lambda row: row[1].casefold(), limit=2)
assert top[0] is rows[1] and top[1] is rows[2]
```

Both ash entries have equal keys. The earlier one wins even though its identifier is higher. A literal `1` for the second key would use the original spelling. The first column has index zero.

## Choose the interface

* `speedups.columns.rank_columns(rows, primary, secondary, limit=None)` uses the [portable ranking operation](order.md). It works without a compiler.
* `speedups.columns.rank_columns_bundled` calls the compiled column engine explicitly. It requires a matching [native wheel](first-install.md).
* `Accelerator.from_bundled().rank_columns` chooses between two compiled methods for each request. At 256 rows or more, a full order or a limit strictly above one quarter of the input goes to dictionary grouping with direct field getters. Everything else goes to the column engine. The choice costs one length and limit check and, on the grouping path, construction of any field getters. No rows are sampled. Each engine may load its extension on the first use.
* `Accelerator(strategy="direct").rank_columns` sorts eagerly. `Accelerator(verify=True)` first runs the normal method and then checks the result against an additional complete ordering. This makes extra calls to both functions.

## What the caller promises

Supply an exact tuple of rows. For each key choose a nonnegative plain integer column index or a callable. A column requires all rows to be exact tuples with that field present. If both keys are functions, rows can be other objects. Every value returned by one key must have one exact built-in type across the batch, chosen from `int`, `str` or `bytes`. Different columns can have different types. The functions must be pure, total and safe to skip. A limit is `None` or a nonnegative plain integer. Booleans are excluded.

The output is a tuple of references to the original rows. Multiplicity and relative order on complete ties are preserved. No result is retained between calls. A zero limit, empty input or singleton invokes neither key. Otherwise the selective methods visit each primary key once. Secondary keys are needed only in non-singleton primary groups that intersect the requested output. A group extending beyond the last place still has to participate in full. Callback order can vary. Inputs outside the contract may give inconsistent behavior. The functions are not validators for untrusted records.

## Why use two methods?

For a small prefix, a heap holds the leading primary values. Extra rows at the boundary remain possible winners. Only when the boundary moves down can every extra position at its former value be dropped. For a long list, grouping can avoid ordering the same primary value over and over. Storage can grow to the full input size if everyone ties.

[The earlier comparison](../benchmarks/accelerator/frontier/RESULTS.md) measured individual methods and motivated this rule. The column engine missed its target across the full set of 30 new jobs, even though it won on many short prefixes. Those binaries were compiled for the test host. The release builds use the same C source with a macOS 11 deployment target. [The separate package trial](../benchmarks/accelerator/rank-route/RESULTS.md) used 99 new applications. The combined rule took about 27% less time in total than the fastest fixed control. That control won more individual jobs. [Changing the mix](../benchmarks/accelerator/rank-route/MIX.md) can reverse the recommendation.

[Twelve limits on unchanged rows](../benchmarks/accelerator/rank-width/RESULTS.md) exposed a boundary in the released method. Asking for 1,025 rows instead of 1,024 out of 4,096 reduced aggregate times on 18 synthetic applications by 27% and 24%. The direct Getters path ran faster in total across the eight intermediate limits than the released rule or the experimental Width implementation. The prototype remains outside the package.

[Speedups Prefix](../benchmarks/accelerator/rank-prefix/README.md) provides another option for intermediate limits. In a separate 24-application trial it beat the strongest fixed control by 1.1385× and 1.1706× in aggregate. It lost consistently on a reverse-ordered rail archive. Its independent `speedups_prefix.rank` import leaves the behavior of `Accelerator` unchanged.

Measure your own prefix lengths, key costs and tie frequencies. For file input the complete cost can be dominated by [launch and parsing](../benchmarks/accelerator/rank-launch/RESULTS.md).
