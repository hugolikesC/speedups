# Do fewer evaluations make a batch faster?

**The primary method lost to Python's built-in LRU.** On 24 observations
at capacity 16, CPython 3.15.3 took 19.79 ms using the built-in cache and
20.75 ms with delayed eviction. The latter saved 1,151 calls, but won on
only four observations. All three interpreters favored the built-in cache
on the primary comparison. Direct execution took 27.06 ms on 3.15.3.

[Short report](SUMMARY.md) · [All times](RESULTS.md) · [Work limits](BOUNDS.md)
· [Package comparison](package/RESULTS.md) · [Memory](O/README.md)
· [Compiled loops](native/SUMMARY.md)

## Protocol and limitations

We [locked the primary method](https://github.com/hugolikesC/speedups/commit/1209e07498c2a398e3a7436c2fd44d33cebe4541)
before inspecting application inputs. The [application hashes](inputs.json),
[Git workload](source.json), [independent checks](S/README.md), [complete
roster](sources.json) and [screens](https://github.com/hugolikesC/speedups/commit/3f5c05162926289374db9596da942441f77dd7b4)
preceded the timing runs. The [plan](PLAN.md) identifies the primary score.
The [audit](AUDIT.md) records a separate output lifetime failure and the
treatment of F's measured decisions during replay.

Every test starts with an empty cache. An immutable function maps each
string ID to a shareable result. Each list arrives only after the previous
output is produced. All methods return the same ordered plain lists. Each
memoizing method must retain the last K distinct IDs at each boundary.
Direct evaluation serves as the uncached comparison.

The original scratch and ordered generators keep their last output list
alive while suspended. Their lookup tables contain the right entries.
They fail a stricter requirement of releasing all references to discarded
answers before handoff. The measurements deliberately collect all rows.
See [evidence and repair](lifetime/README.md) and the [separate package
experiment](package/README.md). The original implementation stays frozen.

## Methods

- [Controls](controls.py) include direct mapping, Python's built-in LRU,
  explicit OrderedDict LRU and the original scratch dictionary. Scratch
  updates recency on every access but delays eviction until the list ends.
- [B](B/README.md) and [C](C/README.md) use last occurrences to form the
  boundary cache. [F](F/README.md) chooses between built-in LRU and
  temporary reuse based on measurements within a run. Their temporary
  workspaces may hold more than K answers.
- [D](D/README.md) looks one request ahead. [E](E/README.md) uses
  farthest next use within the current list. [R](R/README.md) uses
  windows of at most K requests. These implement the stricter service
  model with K resident results and mandatory admission.

The [work analysis](A/README.md) proves separate minima for strict service
and scratch. The [independent probes](H/README.md) check adversarial
behavior. [Boundary continuations](P/README.md) expose wrong membership
even when every output value is correct. The [allocation study](O/README.md)
uses separate reference implementations.

## Applications

[Grocery receipts and stock](G/README.md), [highlighting and print
previews](I/README.md), [billing and parcel manifests](J/README.md),
[colors and audio metadata](K/README.md), [document editing](L/README.md)
and [transfers and sorting](M/README.md) provide two streams each.
[Git review and guide archives](N/README.md) use public revisions and
are reported separately. All use seeds 131047 and 700823.

The [batch planner](Q/README.md) and [greedy bound](greedy/README.md)
concern producers who can merge requests before submission. The
[17-ID demonstration](cycle/README.md) pays for grouping and compares
against an extra cache entry. These are separate experiments.

## Reproduce from the root

~~~sh
python3 -B benchmarks/batched-cache/check.py
python3 -B benchmarks/batched-cache/report.py --check
python3 -B benchmarks/batched-cache/report.py
python3 -B benchmarks/batched-cache/certify.py
PYTHONHASHSEED=280173 python3 -B benchmarks/batched-cache/measure.py --screen
PYTHONHASHSEED=280173 python3 -B benchmarks/batched-cache/measure.py --stage apps --capacity 16 > trial.json
python3 -B benchmarks/batched-cache/measure.py --verify trial.json --replay
~~~

Use `--repeat` for the second seed and `--capacity 64` for sensitivity.
Generating `--stage source` or checking `certify.py --verify-history`
requires a full clone. The offline [pattern archive](N/equality.json)
uses first-occurrence numbers and omits all file contents. Rebuilding the
tables from stored trials needs no Git history or network.

The raw files use the stage, capacity, interpreter tag and seed in that
order. Their digests check for changes. Rounds use the same balanced
position and neighbor design for all methods. For each case and seed the
reported time is the median of 20 measured calls following two warmups.
The separate package run uses 12 measured calls. This is one machine and
a small set of related streams.
