# Does fixing small overflows help?

**At 1,024 entries and one request per list, a repeating cycle of 1,025
IDs exposed a 37-fold slowdown in our original C cache.** The [replacement
loop](../trim/README.md) removed most of that cost. A direct C loop was
still faster on this cheap function. At 16 entries the original and the
replacement cache were close on the familiar applications.

[Short report](SUMMARY.md) · [All measurements](RESULTS.md) · [Plan](PLAN.md)

Both experimental loops can be [built into fresh directories](../install/README.md)
for local use without modifying the main package.

## Why these controls?

[Flat](../plain/README.md) and [chain](../chain/README.md) can rebuild their
tables after a single excess entry. Trim closes the hole left by a deleted
key, repairing other positions only when their lookups cross that hole.
All three implementations evaluate the same IDs in the same order.
We verified that order on every list, including empty lists.

The ordinary controls use Python’s list and map built-ins with either a
plain callable or a newly constructed LRU. Two [matched drivers](../tax/README.md)
use one C call per list with the same choices. The latter drivers add
type checks. Each pair of controls has identical evaluator calls. All
methods process the same inputs and return a fresh list for every list.

The [ten stress cases](../confirmation/Q/README.md) vary capacity and
grouping. The twelve [earlier tasks](../../README.md) use the original
seeds and limits. None of the new confirmation tasks contributes to
these results. The [test selection](https://github.com/hugolikesC/speedups/commit/06df74f56cdac1501502304c1b9392d80249352f)
and [timing code and catalog](https://github.com/hugolikesC/speedups/commit/8a332c5c3cd16960f004a4e8f821d129e4bed5e8)
preceded the [observations](https://github.com/hugolikesC/speedups/commit/8727cabe35b33e2f3d2b360bd7782e0a157a94e1).

## Reading the times

The timer covers fresh iterators and caches, callbacks, eviction and all
ordered output lists through exhaustion. Inputs, reference computations,
compilation, module import, verifying results and disposing of collected
outputs are outside the timer. Call-order replay precedes timing and can
warm string hashes. The stream caches themselves begin empty.

Each stream has two warmups and fourteen balanced measured rounds per
method. The paired orders balance position and immediate predecessors.
In all, 88 stream configurations across seven methods and three interpreters
produced 25,872 measured durations. Each interpreter built each extension
once. The same four compilation times recur in its eight files. The three
interpreter builds used macOS on the same arm64 machine. Small differences
can reflect noise. No other machine or architecture was measured.

## Reproduce

From this directory with Python 3.10 or newer, verify every distinct
input, check rejection of altered samples and rebuild all tables without
a compiler, Git history or external data.

~~~sh
python3 -B trial.py --check
python3 -B report.py --check
python3 -B report.py
~~~

For actual replay, use a conventional GIL-enabled CPython installation
with development headers and a C11 compiler. These commands compile local
sources into temporary directories. New recordings require one of the
three versions listed in the results. Replay works independently of the
recorded interpreter tags.

~~~sh
export PYTHONHASHSEED=280173
python3 -B trial.py --replay
python3 -B trial.py --measure new-directory
python3 -B trial.py --verify grid-1024-315-469511.json
~~~

See [the separate test against a larger LRU](../confirmation/SUMMARY.md)
for the effect of increasing the permanent entry limit.
