# Sum many choices in one call

For a single integer result from a JSON file, the [standalone command](../benchmarks/accelerator/query-command/RELEASE.md) accepts a subset of the table syntax below. See its [measured first runs](../benchmarks/accelerator/query-command/SUMMARY.md) and [download](https://github.com/hugolikesC/speedups/releases/tag/sum-v1.0.0).

A warehouse has two orders and two offers. Each offer can handle only certain parcel lengths. To price all compatible pairs, multiply each order's quantity by each qualifying unit price. If all you need is a total, you can often avoid visiting the full set of pairs.

```python
from speedups.accelerator import Accelerator

orders = ((2, 7, 0, 6), (3, 8, 0, 9))
offers = ((1, 6, 100, 0), (2, 10, 150, 0))
data = {"orders": orders, "offers": offers}
engine = Accelerator()
question = "sum(o[0]*q[2] for o in orders for q in offers if q[1]>=o[3])"
assert engine.sum_query(question, data) == 950
```

Both prices apply to the first order. Only the larger offer can handle the second order. The answer is 2 × (100 + 150) + 3 × 150.

## Choose the interface

| Desired answer | Use | Input |
| --- | --- | --- |
| One total written like a Python comprehension | `sum_query` | A string and a dictionary of named tables |
| One total across independent choices | `sum_product` | Tuples and a formula |
| Counts and formula sums grouped by a root field | `grouped_totals` | Tuples, edges, a field and a formula |
| Counts and products of row weights grouped by a label | `join_totals` | Tuples, equality edges and a label field |

The first three are also available from [speedups.sum_query](../speedups/sum_query.py). The fourth and a SQL generator are in [speedups.joins](../speedups/joins.py). The implementation imports calculation code as needed. Nothing runs in the background.

## What the query string means

The query is a limited data format. The parser reads the structure of one expression and never calls `eval` or `exec`. There is no evaluation of caller variables or functions.

* Write `sum` of a generator, on one printable ASCII line of at most 1,024 characters, without comments. Give every table and row a distinct identifier starting with a letter. Keep the name `sum` for the outer operation. Pass a plain dictionary with string keys. To use one table twice, give it two distinct keys.
* Each loop chooses one physical row. The first loop has no condition. Each later loop may include one comparison between a field of its own row and a field of an earlier row. The comparison can face either way. Use `==`, `!=`, `<`, `<=`, `>` or `>=`. Without a condition, every row is a choice.
* Arithmetic uses field references such as `q[2]`, integer literals, parentheses, addition, subtraction and multiplication. A unary minus can negate a literal. The result is an exact integer. Unsupported syntax raises an exception before calculation. A missing table is an error.
* Tables are tuples of rows. Each row is a tuple of four plain Python integers. Field numbers start at zero. Every field and literal must lie between −1,000,000 and 1,000,000. Booleans do not qualify. Duplicate rows contribute separately. A selection still includes one row from a table even when the formula never mentions it. Empty tables yield zero for a scalar or no groups for a grouped result.

## Express the same calculation as tuples

```python
tables = (orders, offers)
price = ("*", ("col", 0, 0), ("col", 1, 2))
edges = ((0, 3, "<=", 1),)
assert engine.grouped_totals(tables, edges, 1, price) == ((7, 2, 500), (8, 1, 450))
assert engine.sum_product(tables, price) == 1250
```

The first edge describes the second table. Read each `(parent, a, op, b)` as the earlier parent row's field a compared with the new row's field b. Here the order's length must be at most the offer's capacity. Use the special relation `*` for no condition. The grouping field is on the first table. Results are sorted by label, preserving groups with positive counts even when the sum is zero. The independent calculation drops the condition and includes all four pairs.

A formula is an integer, a `("col", table, field)` reference or an `(operator, left, right)` tree. A leaf contributes one distributed term. A plus or minus adds term counts and multiplication multiplies them. For example, multiplying two sums of three fields gives nine terms. This bound applies before cancellation or merging equal terms.

| Operation | Tables | Rows per table | Nodes | Levels | Terms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Independent choices | 1–8 | 65,536 | 127 | 32 | 256 |
| Grouped or filtered choices | 1–8 | 16,384 | 95 | 32 | 64 |

A query string uses the independent limits when there are no conditions. The grouped tuple interface always uses the second row. The data contract assumes trusted local workloads within these bounds. The default checks every row. `check=False` is for tables whose representation and bounds you have already verified. It skips that walk and still expects valid input.

## When every edge is equality and each row has a weight

```python
rooms = ((2, 7, 0, 4),)
meals = ((3, 7, 0, 0), (-3, 7, 0, 0))
assert engine.join_totals((rooms, meals), ((0, 1, 1),), 3) == ((4, 2, 0),)
```

This narrower operation uses row field zero as the weight and fields 1 through 3 as keys. Each edge has only three entries `(parent, a, b)`. It permits 1 to 12 tables with up to 32,768 rows of four signed 32-bit integers each. A choice contributes the product of all its weights. The Python totals use arbitrary precision. The [separate release guide](../benchmarks/accelerator/tree-join/RELEASE.md) covers SQLite, its signed 64-bit limits and the optional compiled file format.

## Compare and verify

`Accelerator(verify=True)` computes a second answer by reducing each distributed term separately. It can be much slower. Both paths share the same query reader. A difference in the arithmetic result raises an assertion. The `direct` strategy runs only that independent calculation. The `auto` and `reuse` strategies both start these operations with no saved plan. A later call receives no prebuilt index from an earlier one.

Rearrangement works because the operations use exact integers and choices in different branches are independent once their parent row is fixed. A second constraint between branches, rounding individual prices or requiring the individual rows changes what can be combined. A short ordinary Python loop can win when there are only a few choices.

[Independent formulas](../benchmarks/accelerator/cartesian/SUMMARY.md) · [Mixed comparisons](../benchmarks/accelerator/expressions/SUMMARY.md) · [Weighted joins](../benchmarks/accelerator/tree-join/SUMMARY.md)

Those measurements time the underlying calculations under their stated contracts. They exclude the public text reader and row checks. The independent public path uses the close rival CR from the earlier formula study because it led on the additional applications. That choice came after viewing those results. The grouped path uses the preselected AS method. Neither choice guarantees a faster answer on an arbitrary query.

## When a whole command pays off

With metadata from 3,439 public documents, the checked package beat 24 direct Python comprehensions on both interpreters. The ratios of summed job medians were 7.19× and 6.58×. The specialist programs written for those questions still won most comparisons. The [document study](../benchmarks/accelerator/sum-query/TRANSFER.md) includes startup and JSON decoding after the metadata export. [Smaller synthetic jobs](../benchmarks/accelerator/sum-query/RESULTS.md) often ran faster as direct loops.
