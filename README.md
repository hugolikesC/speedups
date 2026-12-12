# Speedups

Reusable algorithms for ordinary software, with differential tests and measured baselines. The examples run locally on generated data. The core package uses only the Python standard library.

[Performance reports](reports/README.md) · [Experiment catalog](labs/README.md) · [Benchmarks](benchmarks/README.md)

## Choose by workload

| Workload | Start here | When to skip it |
|---|---|---|
| A batch of pure function calls with unknown repetition | [AdaptiveMap](docs/adaptive.md) | Calls have side effects or equal keys can give different answers |
| Unknown number of future queries on the same data | [AdaptiveQuery](benchmarks/queries/README.md) | You already know which method is cheaper |
| Concurrent calls requesting the same data | [SingleFlight](docs/flight.md) | Keys almost never repeat |
| Many percentile or count queries on a static series | [RangeIndex](docs/ranges.md) | Very short slices or one query |
| Bookings, job queues and resource utilization | [IntervalIndex](docs/intervals.md) | You only need a single report |
| File changes, filters, arithmetic and scheduling | [Standalone experiments](labs/README.md) | Check each lab’s setup and baseline |

## Decide when to reuse work

~~~python
import json
from speedups import AdaptiveMap

total = AdaptiveMap(lambda text: sum(json.loads(text)))
answers = total(["[2, 3]", "[3, 4]", "[2, 3]"])
assert answers == [5, 7, 5]
assert total.last.evaluations == 2
~~~

The selector uses a short sample of the real input and chooses whether to keep sharing results. Across seven trials on a repetitive JSON workload it took 0.187 ms versus 38.62 ms for recomputation and 0.199 ms for grouping with a dictionary. On 100,000 cheap unique operations it took 1.44 ms versus 1.43 ms for direct mapping. The [eleven-workload comparison](reports/adaptive.md) includes shifting input distributions. For long inputs use the bounded [streaming interface](docs/adaptive.md).

**Independent test.** The original selector beat plain mapping on 3 of 10 [additional workloads](benchmarks/holdout-v04.json) using fresh inputs, and beat the fastest fixed alternative on one. Late repetition was difficult to spot. See [how to interpret both tests](benchmarks/README.md).

## Delay expensive setup

[AdaptiveQuery](benchmarks/queries/README.md) decides when a sequence of requests justifies building an index. You supply two equivalent methods and their estimated costs. In a [mixed workload](reports/queries.md) with eight datasets and one heavily used dataset, it took 0.64 ms compared with 1.67 ms for preparing everything and 8.06 ms for always scanning. Preparing everything won when all eight datasets saw heavy use.

## Summarize a job history

~~~python
from speedups import IntervalIndex

jobs = IntervalIndex([(1, 5), (3, 7), (7, 10)])
stats = jobs.query(2, 9)
assert (stats.overlaps, stats.total, stats.covered, stats.peak) == (3, 9, 7, 2)
~~~

For 8,192 jobs and 256 wide windows, a blocked index took 9.59 ms including construction. A full sparse table took 13.57 ms and repeated sweeps took 888.94 ms. A direct sweep won on one query. See the [comparison](reports/intervals.md) and the [CSV example](docs/intervals.md).

## Repeated percentile queries

~~~python
from speedups import RangeIndex

ticks = RangeIndex([12, 8, 8, 150, 16, 90, 2])
assert ticks.median_low(0, 4) == 8
assert ticks.count(1, 6, 8, 90) == 3
~~~

For 256 wide windows over 32,768 integer samples, rebuilding the index and answering every query took 30.14 ms in plain Python and 3.33 ms with the optional NumPy batch path. A NumPy histogram took 9.25 ms, NumPy partition took 29.92 ms and sorting each Python slice took 339.93 ms. **Sorting won on short windows.** The [guide](docs/ranges.md) includes a command-line example, measured tradeoffs and the [individual trials](benchmarks/ranges-v04.json).

## Avoid repeated work

Use [SingleFlight](speedups/flight.py) when multiple callers can safely share the result of the same read. It limits simultaneous loads and keeps one request in progress for each key. A finite batch also removes duplicates before scheduling and restores the original order.

~~~python
import asyncio
from pathlib import Path
from speedups import SingleFlight

async def read(name):
    return await asyncio.to_thread(Path(name).read_bytes)

async def main():
    async with SingleFlight(read, concurrency=4) as files:
        first, second, third = await files.get_many(
            ["README.md", "pyproject.toml", "README.md"]
        )
        assert first == third
        print(files.stats.started)  # 2

asyncio.run(main())
~~~

From the repository root, Python 3.10 or later is enough to run this example. Install the package into a project with `python -m pip install .` or copy the [module](speedups/flight.py). See the [usage guide](docs/flight.md) for sharing boundaries, cancellation and caching.

## Shared reads of compressed data

The [benchmark](benchmarks/flight.py) decompresses local zlib blocks and hashes the original data with SHA-256. Each method receives the same 256 keys in the same order and has four workers. Every digest is checked. Here are median speed ratios relative to a bounded parallel worker pool that performs one load per request.

| Distinct keys | Independent loads | Shared loads | Group once with a dictionary | Join in flight | SingleFlight batch |
|---:|---:|---:|---:|---:|---:|
| 8 | 256 | 8 | 26.99× | 6.89× | 19.11× |
| 64 | 256 | 64 | 3.84× | 2.40× | 2.83× |
| 256 | 256 | 256 | 1.00× | 0.77× | 0.71× |

When the whole batch is known, grouping keys with a dictionary is a strong baseline and was fastest on the most repetitive input. In-flight sharing also works for callers that arrive separately. **For unique reads, prefer a plain worker pool.** The coordination costs extra time in that case.

[Recorded measurements](benchmarks/flight-v04.json) include the platform, work counts and times. Each input block contains 131,080 bytes before compression. The script excludes input generation, warms each method, randomizes execution order and uses five timed trials. The results describe one host and workload.

## Run it yourself

~~~sh
python3 -B -m unittest discover -s tests -v
python3 -B benchmarks/flight.py
~~~

Timing varies with hardware and system load. The tests check the work and output independently of elapsed time.

## More experiments

The [standalone labs](labs/README.md) cover other workloads. Each includes a reference check and a benchmark. Browse the list with `python3 -B tools/labs.py list`. The labs live in the source checkout and have their own requirements.
