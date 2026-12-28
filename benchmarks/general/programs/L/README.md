# One breakpoint search for a complete report

An integer control can change on every request while the report has only a limited number of possible answers. Compile the points where any rule can change. One search then selects the entire immutable answer, even after a backward seek.

Run `python3 -B -bb check.py` with Python 3.10+ and the standard library. It compares all three implementations with an independent evaluator, prints work counts for seeds 1 and 2 and checks ties, reversed queries, prefixes and fallback decisions.

```python
from trial import optimized

job = ("load", 2, ((0, 2, 5, 30), (1, 4, 6, 8)), (4, 5, 1, 4, 6, 2, 0, 3))
assert optimized(job) == ((30, 8), (0, 8), (0, 0), (30, 8),
                          (0, 0), (30, 0), (0, 0), (30, 0))
```

At time 4 both zones draw power. At time 5 the first interval has ended. The second request for time 4 must still give the same two readings.

## Inputs

`cases(seed)` supplies four jobs. Each contains an operation, a group count, static rows and a tuple of integer positions. Every position returns a tuple of group totals in zero-based group order, including empty groups. The batch length is known. No method inspects later positions to choose an answer.

| Operation | Row fields following the group number | Contribution at position x |
| --- | --- | --- |
| `load` | start, end, watts | Watts from start inclusive to end exclusive |
| `cards` | advance, inset, line cap, line height, frame height | Frame height plus the height of the fewest lines fitting the text at width x minus inset, capped even when space runs out |
| `kits` | pieces per kit, list price, first quantity, bulk price, second quantity, volume price | Cost per kit using the highest applicable price tier at x kits, with thresholds in pieces |
| `restock` | stock, shelf limit, units per carton, carton price | Cost of whole cartons covering the shortfall up to the smaller of x and the shelf limit |

Use positive advances, caps, piece counts and pack sizes, ordered endpoints and increasing quantity breaks. Prices are integer cents. Card layout uses continuous advances without word boundaries.

## How it works

`direct` accumulates all groups in a single pass over the rows per position. The indexed methods derive a starting vector and changes of the form `(first_position, group, delta)`. For example, a card can fit in k lines exactly when its width reaches the inset plus the advance divided by k, rounded up. Each such cut removes one line. Multiple cuts can coincide.

`strong` sorts changes separately by group, builds prefix sums and caches exact position answers. `optimized` sorts all changes together. It freezes the full vector just before each distinct cut and once at the end. At x, the count of distinct cuts at most x selects the vector after all changes through x. Tied changes are therefore atomic. All tables are built within a call and discarded on return. Repeated replies can share immutable tuples.

For seed 1 the deterministic counts include all requests and the full snapshot construction. A slot holds one reference to a group total. Searches count calls to binary search, whose lengths differ between methods.

| Application | Direct row visits | Changes | Group searches | Selected searches | Snapshot slots |
| --- | ---: | ---: | ---: | ---: | ---: |
| Power | 18,432 | 192 | 4,608 | 192 | 4,632 |
| Cards | 10,240 | 168 | 2,256 | 160 | 2,384 |
| Kits | 17,920 | 160 | 4,280 | 224 | 3,020 |
| Restocking | 3,072 | 681 | 186 | 186 | 0 |

Let B be the number of changes, U the number of distinct cuts, G the group count, N the row count and Q the position count. The joint index costs O(N + B log(B+1) + G(U+1)) to build and O(log(U+2)) per position. It uses O(B + G(U+1) + Q) slots including answer references. Group tables store O(B+G) entries and make G searches per distinct position. Their memo also retains one G-element answer per distinct position. Neither approach promises a runtime gain. Copying vectors at many unused cuts can cost more than the searches saved.

Both indexed methods scan directly for fewer than four positions. Discovery stops at the first change beyond `min(8192, N*Q//4)` and switches to direct after paying for that partial discovery. If `G*(B+1)` exceeds 32,768 or B exceeds the maximum GQ group searches, the joint method uses the group tables with the changes already discovered. Restocking trips the second rule. It still pays to generate and index 681 changes for 32 queries, so a direct scan may win. Many tied cuts can make this rule too conservative.

Even an admitted joint index can lose on repeated inputs. Alternating positions 4 and 5 in the example for 80 requests takes 80 joint searches against just four group searches with exact memoization. This technique assumes fixed additive rules with cheaply enumerable integer changes. Edits to the rules themselves require rebuilding the index.
