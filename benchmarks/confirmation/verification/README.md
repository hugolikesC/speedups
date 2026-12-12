# What a batch shortcut must check

These follow-ups were designed after seeing the locked results. They expose
boundaries of [K](../K/README.md). The new measurements do not change the
[original ranking](../RESULTS.md). They change the advice about using K.

## Wrong answers on list subclasses

An eight-item [example](I/witness.py) overrides list equality but leaves the
strings untouched. It treats the list containing one uppercase letter as
equal to its lowercase counterpart. K copies the first answer, giving 97 at
position 2 where Python's `ord("A")` is 65. A second example reaches the
periodic copy. Both can also hide errors. The [full checks](I/README.md)
include 227 passing trials with ordinary lists and a separate [cost
comparison](I/cost.csv).

The [original contract](../../universal/README.md) said a finite list.
Under that wording K does **not** meet the full contract. For the published
timings the factories return built-in lists and [the runner](../measure.py)
checks output values and types. Keep that historical comparison separate
from the new [adapter](../K/normalize.py). It materializes the members of a
list subclass in iteration order before comparing ranges. It preserves object
identity. It passes the examples, including error positions, and both prior
eligibility checks on three interpreters. The key contract still applies.

## When repeated work is cheaper than checking equality

The [stress batches](J/README.md) include a record holding a half-megabyte
buffer and a small ID. The callback returns just the ID. Separate copies of
the same buffer make equality checks expensive. K did 32 calls for 512 items
and still took 7.041 ms on Python 3.15.3. The faster direct loop took 8.6 µs.
The ratio is sensitive to a very small denominator. Another case concentrates
colliding hashes inside the batch. A third uses an expensive key projection.

| CPython and raw trials | ID extraction | Interior collisions | Hidden projection |
|---|---:|---:|---:|
| [3.15](J/stress-315.json) | 818.36× | 147.40× | 61.37× |
| [3.10](J/stress-310.json) | 674.36× | 113.74× | 1.46× |
| [3.13](J/stress-313.json) | 1,330.55× | 138.14× | 61.56× |

Here each ratio is **K time divided by the faster direct median**. Greater
than one means slower. There is no general bound on the cost of comparing or
hashing keys. The list adapter fixes a correctness issue and does nothing to
reduce those costs.

## When a block really does repeat

On [4,608 menu rows](G/README.md) with exactly 48 repeating strings, K cut
the Python 3.15 median from 2,457 µs to 112 µs. A dictionary took 225 µs.
The [segment implementation](G/bench.py) checked whole blocks and repaired
exceptions using a cache. It took 79 µs. With one late edit it took 86 µs
and still rendered every row correctly. On 729 rows derived from an earlier
README the dictionary took 55 µs and segments took 54 µs. That is a much
smaller difference. See the measured rounds on [3.15](G/times-315.txt),
[3.10](G/times-310.txt) and [3.13](G/times-313.txt).

## Recheck

~~~sh
cd benchmarks/confirmation/verification
python3 -B I/witness.py
python3 -B I/check.py
python3 -B check_adapter.py
python3 -B check_results.py
python3 -B J/stress.py --report J/stress-315.json
~~~

The historical source comparison requires the Git object identified by
[G](G/README.md) only when regenerating its inputs. Checking saved timings
and the subtype examples works offline in an exported tree.
