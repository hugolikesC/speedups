# How much of the improvement survives a larger ordinary cache?

**The larger cache won the primary comparison.** Across 24 new synthetic
tasks with two seeds, the built-in LRU with additional permanent slots
took 25.36 ms. Chain took 27.35 ms and the 16-slot built-in LRU took
34.58 ms. These are sums of paired medians on one Mac with CPython 3.15.3.
At 64 entries the total favored chain over both bounded alternatives.

[Short report](SUMMARY.md) · [Every timing comparison](RESULTS.md) · [Memory](MEMORY.md) · [Try chain locally](../install/README.md)

## Choice, inputs and timing

The [plan](PLAN.md) selected the [original chain implementation](../chain/README.md)
and a stronger competitor [before the new tasks were prepared](https://github.com/hugolikesC/speedups/commit/c6eadfeaa46858cf1919195e2948a66fb5b25358).
No candidate was replaced. The [code, tasks and expected outputs](https://github.com/hugolikesC/speedups/commit/06df74f56cdac1501502304c1b9392d80249352f)
preceded the [timed observations](https://github.com/hugolikesC/speedups/commit/3e5715a656f2ad86e3760850cd7811b0000f0519).
All twelve pairs qualified. Each link describes the queries and preparation.

| Area | First task | Second task | Requests, two seeds |
|---|---|---|---:|
| [Museum labels](C/README.md) | Accession order | Gallery proofs | 3,636 |
| [Public transit](D/README.md) | Stop boards | Route directory | 3,299 |
| [Music queues](E/README.md) | Queue seconds | Album cards | 3,444 |
| [Recipe editing](F/README.md) | Ingredient picker | Recipe cards | 3,397 |
| [Text layout](G/README.md) | Advances | Proofing | 3,567 |
| [Weather displays](H/README.md) | Dashboard | Gauge reports | 3,072 |
| [Palette and layers](I/README.md) | Twill | Dabs | 5,856 |
| [Word forms](J/README.md) | Item plurals | Gloss cards | 3,369 |
| [Web publishing](K/README.md) | Recipe permalinks | Handbook links | 3,780 |
| [Meter reports](L/README.md) | Electricity reports | Water display | 5,144 |
| [Tournament results](M/README.md) | Pool standings | Handball display | 3,948 |
| [Geometry](N/README.md) | Ruler redraw | Hatch export | 3,806 |

A second suite uses the [earlier application generators](../../README.md)
with the new seeds. All five methods receive each complete list in order.
A new application cache starts at each timing. Inputs have already been
prepared and used to verify answers and call counts, so Python can reuse
string hashes. The clock includes iterator creation, all callbacks, cache
management and collecting the full result. It excludes module imports,
C builds, generating data, computing the competitor’s capacity, checking
results and releasing the final collection. There are two warmups and ten
measured rounds per method with balanced positions and adjacent pairs.
Across both suites, two capacities and three interpreters, the 24 recordings
contain 21,600 measured durations. Counts come from a separate pass.

## Capacities

- K limits the answers chain can reuse between lists. During a list it
  keeps the incoming answers plus all new ones. P is the largest such count.
  The larger built-in LRU retains P entries across lists. It gets P free
  for each complete stream, including when it is smaller than K because
  there are fewer than K distinct IDs in total.
- [Every-hit capacity](A/README.md) finds the least LRU capacity preserving
  each chain hit. [Total-call capacity](B/README.md) answers the weaker
  question of how many slots match the total. [Examples](R/README.md)
  show the gap can grow with the number of lists. The [bitset oracle](P/README.md)
  checks evaluator counts independently.
- P counts entries. It is neither a byte budget nor a cap on total live
  objects. The [memory experiment](O/README.md) contrasts dropping and
  retaining output lists. It runs separately from the clocks.

## Reproduce

Use Python 3.10 or newer. From this directory the following commands run
offline and do not need a compiler. The first verifies the answers and
work bounds against [the pinned catalog](catalog.json). The main report
checks every timed recording and the [structural audit](S/README.md).

~~~sh
python3 -B drive.py --check
python3 -B check.py
python3 -B report.py
python3 -B memory.py
~~~

For replay and new trials, use GIL-enabled CPython with development headers
and a C11 compiler. Use the same interpreter for the entire invocation.
Temporary builds are automatically removed.

~~~sh
export PYTHONHASHSEED=280173
python3 -B drive.py --replay
python3 -B drive.py --stage apps --capacity 16 > trial.json
python3 -B drive.py --verify trial.json
python3 -B memory.py --measure > trace.json
~~~

Use `--repeat` for the second seed or `--stage familiar` for earlier
generators. The command `python3 -B drive.py --series new-directory`
uses the exact recorded versions only. It writes eight files without
overwriting earlier ones. The [overflow grid](Q/README.md) supplies
separate stress inputs and contributes nothing to this study’s totals.
