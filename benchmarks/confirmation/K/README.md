# Reusing work in ordered batches

**Use ordinary built-in lists with the measured implementation.** A subclass
overriding equality may cause a wrong result or hide a required error.
See the [reproduction](../verification/I/README.md). The post-study
[adapter](normalize.py) uses the original member objects in iteration order
and removes container overrides. Replace `from candidate import run`
with `from normalize import run` in the example below when needed.

`run(fn, items, key=None)` returns a list of answers in input order and the number of actual calls to `fn`. It uses the Python standard library on CPython 3.10 through 3.15.

~~~python
from candidate import run

rows = [[1, "12"], [2, "30"], [3, "12"]] * 100
answers, calls = run(lambda row: int(row[1]), rows, key=lambda row: row[1])
assert answers == [12, 30, 12] * 100
assert 2 <= calls <= len(rows)
~~~

Supply a stable list, a pure deterministic operation and immutable or safely shareable answers. Items must be valid dictionary keys unless a pure, total, stable projection supplies them. Equal keys must imply interchangeable results, including failures.

## How the decision works

The first timed calls contribute real answers. Cheap work can continue directly. A dictionary handles irregular reuse in growing blocks. When an opening block is mostly new, the policy checks later windows for repeats before abandoning the table. Expensive projection or hashing can favor a stricter match by object identity. The list keeps all the objects alive throughout the batch.

For ordered cycles, an anchor suggests a distance. Each copied raw position must match the position that distance earlier. Even when the compared ranges overlap, stepping back repeatedly reaches a completed answer. With a projection, the schedule shortcut checks every projected key against a distinct first period. Long strings and byte sequences can use an index by length and a short fragment. A collision can move the fragment to a distinguishing region once. Each hit still requires full equality.

Every skipped call has a matching earlier result. New calls use original items in order, at most once per position. The dictionary count adds earlier paid repeats to the number of entries. Other paths account for direct calls separately. A failed callback stops the batch. The direct map loop on older interpreters converts premature termination into `RuntimeError`.

## Limits and checks

Timings only guide scheduling. A phase change, a misleading sample or expensive comparisons can make direct evaluation faster. The dictionary can grow linearly and pathological hash collisions can still cause quadratic work. Nothing is retained between batches.

Run `python3 -B check.py` here. To include the public contract audit, pass its file as the sole argument, for example `python3 -B check.py "$UNIVERSAL/S/check.py"` with `UNIVERSAL` pointing to `benchmarks/universal`. The local suite uses both real and controlled clock readings to check counts, order, projected records, aliasing, collisions, disrupted cycles and exception cutoffs.

In a local development comparison on CPython 3.15.3, the geometric mean of the fastest of the four original fixed medians divided by this method's median was 1.019× and 1.010× over the 27 public generated cases on seeds 5284291 and 3917647. Each case used fresh inputs, two warmups and a randomized seven-method rotation including E and F. The repeated visit schedules and archive pages benefited. The aligned numerical grid favored direct evaluation. These are training measurements and small differences can reflect noise.
