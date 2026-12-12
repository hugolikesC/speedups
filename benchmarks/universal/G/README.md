# Selective reuse in a fresh batch

Use `run(fn, items, key=None)` when a pure operation may repeat within one list. It returns the answers in order and the exact number of calls to `fn`. The table lasts for one call. Python 3.10 or later and the standard library suffice.

~~~python
from candidate import run

rows = [[8, 3], [4, 5], [8, 3]]
answers, calls = run(lambda pair: pair[0] * pair[1], rows, key=tuple)
assert answers == [24, 20, 24]
assert 2 <= calls <= 3
~~~

Supply a list and a deterministic function with immutable, shareable results. Without a projection, the items must be stable dictionary keys. Otherwise `key(item)` must be pure and total. Equal keys must guarantee interchangeable answers. Direct spans can skip the projection.

## How it decides

The first few evaluations measure actual work and contribute to the output. Cheap stretches run directly. If individual calls become costly, the policy tries a dictionary. A pilot sized partly by the square root of the batch length looks for scattered repeats. Hit rates and observed costs determine whether to continue. After a poor run, short probes at varying offsets can detect a later change. A returning sequence can bring recent results back into the table.

Only exact dictionary matches supply answers. Hash collisions can discourage reuse. Every first occurrence reaches `fn` on its original item. During a lookup window each miss makes one call and adds one entry. Remembering a completed answer makes no call. The table clears between windows at 32,768 entries. A window including restored entries adds at most 4,096, so at most 36,863 keys are retained at once. Object sizes and the output list cost extra.

Timing changes the path and possibly the call count. It cannot change valid answers. Ordinary callback exceptions propagate. A length check catches `StopIteration` on the fast lookup path and raises `RuntimeError`.

## Check and measure

~~~sh
python3 -B check.py
python3 -B check.py --bench
~~~

The checks cover call order, original objects, collisions, unhashable records, cached `None` and callback failures. The optional comparison uses 4,096 fresh synthetic records with 40 readings each. An operation returns an available sum of squares or computes it. The supplied key includes the available result and the full tuple of readings. Two full dictionaries store either answers or first positions.

One run gave these median process CPU microseconds over five rounds with shuffled method order. Times include setup, projection and output. Input generation and result checks are outside the timer.

| Records | Direct | By value | By position | Selective | Selective calls |
|---|---|---|---|---|---|
| Results available | 129 | 2,715 | 2,680 | 193 | 4,096 |
| Only 40 repeated positions | 4,916 | 7,642 | 7,088 | 5,680 | 4,089 |
| 17 repeating traces | 4,692 | 1,309 | 1,386 | 1,409 | 17 |
| Two phases | 2,323 | 1,951 | 1,962 | 830 | 2,113 |
| Same records shuffled | 2,403 | 2,082 | 2,109 | 2,164 | 2,065 |

In the two phases, 2,048 distinct records with available results came first, followed by repeating traces requiring calculation. Selective reuse was **2.80× faster than direct evaluation and 2.35× faster than the better full dictionary**. Shuffling those same records removed the advantage. Direct evaluation won on scarce repeats. The full dictionary won on dense repeats. A cheaper projection, different order or changing callback costs can shift the result.
