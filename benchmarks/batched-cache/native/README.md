# Delayed eviction in two C loops

[Study plan](PLAN.md) · [Interpretation](SUMMARY.md) · [All measurements](RESULTS.md) · [Application sensitivity](sensitivity/README.md)

A [separate stress test](stress/SUMMARY.md) fixes repeated table rebuilds
on a stream of one-item lists. The [follow-up on fresh applications](confirmation/SUMMARY.md) compares
chain with a larger LRU that gets the peak entry count permanently.
[Try chain locally](install/README.md) with an isolated build. The
[matched native controls](tax/README.md) also offer direct and immediate
LRU versions of the list loop for comparison.

An evaluator maps a plain string to a shareable answer. Its caller supplies
complete lists in sequence and needs an ordered result list for each.
When a list is active, retaining its answers until the end can prevent
misses. Between lists every cache must retain exactly the same K most
recently used entries. These are the [package rules](../../../docs/batched.md).

## What changed

- [Flat](plain/README.md) makes one C call per list. An ordinary Python
  dictionary records recency. On overflow the loop scans the dictionary
  and copies the last K entries to a fresh one.
- [Chain](chain/README.md) keeps a table and doubly linked recency order
  in C for an entire stream. A tuple snapshot keeps input keys alive
  through callbacks. The table grows and shrinks with the working set.
- The other four methods are [direct execution, built-in LRU and explicit
  OrderedDict LRU](../controls.py) and [the packaged mapper](../../../speedups/batched.py).
  The two native methods are optional research code. The package installs
  without either one.

We [chose flat as the primary method](https://github.com/hugolikesC/speedups/commit/4fe821aebf34134afa9353239bd95991b860363b)
after seeing the earlier Python results. We [published the code and screens](https://github.com/hugolikesC/speedups/commit/a82db9c77c26126801e6f6b096665990750008e8)
before the timed comparison. Twelve [applications](../README.md) and two
[Git tasks](../N/README.md) were already known. Two [additional views](transfer/README.md)
use glossary terms and identifier previews from nine public files. They
are constructed viewing patterns. The two seeds for each task are related.

## What is timed

All six methods run from cold application caches with the same prepared
requests. Each timer starts before iterator construction and covers
evaluations, eviction, list assembly and the end of the stream. It excludes
input preparation, compilation, module import, answer checking and final
disposal of collected outputs. The compiler cost table counts one build
of each helper per interpreter. Each build is shared by twelve recordings.
Both helpers use identical compilation flags.

Each method has two warmups and twelve measured runs per stream and seed.
We balance execution positions and immediate predecessors. A separate
instrumented pass counts calls and checks each output. The [audit](audit_native.py)
can replay every stream against the reference. Six methods, sixteen tasks,
two capacities, two seeds and three interpreters produce 13,824 timed runs.

## Reproduce from the repository root

Checking saved measurements requires Python 3.10+ and the standard
library. These commands do not compile anything or use Git.

~~~sh
cd benchmarks/batched-cache/native
python3 -B transfer/check.py
python3 -B audit_native.py
python3 -B report.py
~~~

For new measurements use GIL-enabled CPython with development headers
and a C11 compiler. The recorded runs used macOS on arm64. Build and load
costs are outside the application timers. Run the following commands
from this same directory. Temporary extensions are removed on exit.

~~~sh
export PYTHONHASHSEED=280173
python3 -B runner.py --screen --check-roster
python3 -B audit_native.py --replay
python3 -B runner.py --stage apps --capacity 16 > trial.json
python3 -B runner.py --verify trial.json
python3 -B runner.py --stage transfer --capacity 64 --repeat > trial-transfer.json
~~~

Use a full clone for the Git inputs. Then run
`python3 -B audit_native.py --history` to replay the complete matrix of
distinct requests. To measure all twelve groups with one build per helper,
use `python3 -B runner.py --series path/to/new-directory` with one of the
three exact recorded interpreter versions. The command creates new files
and refuses to replace an existing recording.

## Boundaries

Each helper passes the [common checks](../check.py), [boundary probes](../P/README.md),
[independent replay](../H/README.md) and [reference lifetime checks](../lifetime/README.md).
The [work proof](../A/README.md) concerns evaluations under a specified
boundary policy. It makes no promise about clock time. Both C methods can
temporarily hold more than K answers. When memory is a hard limit at every
lookup, compare strict caches directly. For inexpensive functions always
time a plain loop too.
