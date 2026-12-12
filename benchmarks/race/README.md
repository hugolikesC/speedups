# Two paths to the same answer

If two correct algorithms trade places across inputs, a program can give each one a bounded turn and stop at the first answer. [race](../../speedups/race.py) uses a single thread. It requires **resumable, independent computations with equivalent answers**. No repeated keys, training run, prior requests or extra cores are needed.

This uses the established idea of an [algorithm portfolio](https://www.sciencedirect.com/science/article/pii/S0004370200000813). The schedule below gives a bound on calls to the generators. It cannot bound execution time inside one call.

## Try it

~~~python
from speedups import race

def contains(rows, value):
    for x in rows:
        if x == value:
            return True
        yield
    return False

rows = range(1000)
result = race({
    "first": lambda: contains(rows, 999),
    "last": lambda: contains(reversed(rows), 999),
})
assert result.value is True and result.winner == "last"
assert result.total == 2
~~~

This example illustrates the interface. Use the built-in membership test for an actual Python range. For substantial jobs, perform a block of work per yield. The [independent examples](FIXTURES.md) cover directed routes, sorted inventory and log scans.

## Exact work

Call one advance of a generator a step, including the advance that returns the answer. A factory runs only when its method first receives a turn. During a round method *i* receives up to *q wᵢ* steps. The positive integer *q* is `quantum`. The weights default to one. Methods run in the insertion order of the mapping.

Suppose method *i* would return on its *nᵢ*th advance alone. Put *W* equal to the sum of all weights and *Pᵢ* equal to the sum of weights before *i*. Write *nᵢ − 1 = aᵢ q wᵢ + bᵢ*, where *0 ≤ bᵢ < q wᵢ*. With no earlier stop, that answer appears at position

```text
Cᵢ = aᵢ q W + q Pᵢ + bᵢ + 1
```

There are *aᵢ* full rounds, a partial round up to its turn, then the final advances. The actual finish is the minimum of these positions among terminating candidates. The formula assumes a step eventually gives back control. For the first method, *P₁ = 0*, so the total is at most *n₁ W / w₁*. With weights 9 and 1, at most one extra step is spent per nine completed steps of the first method. With one advance per turn, two methods take at most twice as many advances as the faster one in isolation.

Longer turns allow the first method a head start. For *k* methods receiving the same *L = q w* advances per turn, let *n* be the shortest isolated run. The sharp bound is *k n + (k − 1)(L − 1)*. To see it, write *n = a L + r*, with *1 ≤ r ≤ L*. Even if the fastest candidate is last, its answer appears by *a k L + (k − 1)L + r*. The difference from *k n* is *(k − 1)(L − r)*. For example, turns of ten and isolated lengths of 100 and one require eleven advances. The second method waits through all ten advances of the first. This correction narrows an earlier statement that omitted the turn length.

Pass `weights={"first": 9}` to protect the first method. Pass `limit=1000` to allow at most 1,000 advances. If no answer arrives within the budget, `WorkLimitExceeded.counts` gives each method’s count. On success the same counts are available on the result. Exceptions abort execution. The scheduler attempts to close started generators in reverse order. A cleanup failure can replace the result. Factories must return fresh Python generators that can be closed safely. They must agree on their result, including how ties are handled. A race cannot check this promise.

**No elapsed-time guarantee.** One advance can be much more expensive than another. The formula excludes initialization, cleanup, dispatch, memory use, side effects and variable costs within a block. A blocked call can prevent any other candidate from running. A timeout needs a separate execution mechanism.

For operations with different costs per step, compare with [time-weighted turns](../independent-races/README.md).

## Results on generated data

The [measured version](https://github.com/hugolikesC/speedups/commit/da704e1873922a0b7e90f4e1c50ee93360a88ef9) preceded an additional validation check for factories returning previously started generators. All measured factories create fresh generators. The table gives median microseconds over eleven timed trials after two warmups, with method order shuffled on each trial on CPython 3.15.3. A ratio above one favors the equal race. Plain uses bidirectional search for routes, a freshly built set for IDs, and native byte containment for logs. First and second run the two generators to completion separately. Equal and 9 to 1 include the full scheduling call and closing the loser.

Case | Plain | First | Second | Equal | 9 to 1 | Plain / equal
---|---:|---:|---:|---:|---:|---:
route-distribute | 40.33 | 3,198.75 | 25.75 | 81.62 | 443.88 | 0.49×
route-collect | 60.67 | 25.04 | 3,096.21 | 71.25 | 32.17 | 0.85×
route-balanced | 470.33 | 339.54 | 337.46 | 783.71 | 416.46 | 0.60×
ids-snapshots | 3,562.71 | 3,500.88 | 10,751.29 | 4,847.00 | 3,613.83 | 0.74×
ids-manifest | 1,003.08 | 2,402.46 | 55.58 | 157.04 | 909.00 | 6.39×
log-early | 34.88 | 33.46 | 1,051.00 | 73.08 | 37.79 | 0.48×
log-late | 992.79 | 1,051.58 | 33.62 | 81.83 | 421.29 | 12.13×
log-none | 1,018.50 | 1,075.92 | 1,092.88 | 2,220.04 | 1,209.79 | 0.46×

The equal schedule won against the plain method on two of eight workloads. It found a late marker in 81.83 µs versus 992.79 µs for native containment. Knowing in advance to search backward took only 33.62 µs. With no marker, both generators searched practically the entire log. Plain containment won by about 2.18×. The sparse manifest improved 6.39× over building a set, but a fixed binary probe won that case. The [Python 3.10](python-310.json), [3.13](python-313.json) and [3.15](python-315.json) runs expose the dependence on interpreter and implementation.

After adding the fresh-generator check, a [second 3.15 run](recheck-315.json) gave 11.70× over direct for the late marker and 6.22× for the sparse manifest. Direct containment was still 2.13× faster on the absent marker.

## Reproduce

Run these from a source checkout. The [closed-form check](verify.py) independently predicts finishing positions and interruptions. The [fixture checks](check.py) compare each answer with the ordinary implementation. Inputs are built before timing. The benchmark includes fresh task construction, all search work, closing and returning the result.

~~~sh
python3 -B benchmarks/race/verify.py
python3 -B benchmarks/race/check.py
python3 -B benchmarks/race/measure.py --trials 11
python3 -B benchmarks/race/measure.py --report benchmarks/race/python-315.json
~~~
