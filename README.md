# Speedups

Reusable algorithms for ordinary software, with differential tests and measured baselines. The examples run locally on generated data. The core package uses only the Python standard library.

[Performance reports](reports/README.md) · [Experiment catalog](labs/README.md) · [Benchmarks](benchmarks)

## Choose by workload

| Workload | Start here | When to skip it |
|---|---|---|
| Concurrent calls requesting the same data | [SingleFlight](docs/flight.md) | Keys almost never repeat |
| Many percentile or count queries on a static series | [RangeIndex](docs/ranges.md) | Very short slices or one query |
| Bookings, job queues and resource utilization | [IntervalIndex](docs/intervals.md) | You only need a single report |
| File changes, filters, arithmetic and scheduling | [Standalone experiments](labs/README.md) | Check each lab’s setup and baseline |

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

For 256 wide windows over 32,768 integer samples, rebuilding the index and answering every query took 42.33 ms in plain Python and 6.71 ms with the optional NumPy batch path. A NumPy histogram took 11.25 ms, NumPy partition took 39.27 ms and sorting each Python slice took 793.70 ms. **Sorting won on short windows.** The [guide](docs/ranges.md) includes a command-line example, measured tradeoffs and the [individual trials](benchmarks/ranges.json).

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

## What changed in a real workload

The [benchmark](benchmarks/flight.py) decompresses local zlib blocks and hashes the original data with SHA-256. Each method receives the same 256 keys in the same order and has four workers. Every digest is checked. Here are median speed ratios relative to a bounded parallel worker pool that performs one load per request.

| Distinct keys | Independent loads | Shared loads | Group once with a dictionary | Join in flight | SingleFlight batch |
|---:|---:|---:|---:|---:|---:|
| 8 | 256 | 8 | 28.00× | 7.29× | 20.51× |
| 64 | 256 | 64 | 2.86× | 2.76× | 3.52× |
| 256 | 256 | 256 | 1.03× | 0.68× | 0.81× |

When the whole batch is known, grouping keys with a dictionary is a strong baseline and was fastest on the most repetitive input. In-flight sharing also works for callers that arrive separately. **For unique reads, prefer a plain worker pool.** The coordination costs extra time in that case.

[Recorded measurements](benchmarks/flight.json) include the platform, work counts and times. Each input block contains 131,080 bytes before compression. The script excludes input generation, warms each method, randomizes execution order and uses five timed trials. The results describe one host and workload.

## Run it yourself

~~~sh
python3 -B -m unittest discover -s tests -v
python3 -B benchmarks/flight.py
~~~

Timing varies with hardware and system load. The tests check the work and output independently of elapsed time.

## More experiments

The [standalone labs](labs/README.md) cover other workloads. Each includes a reference check and a benchmark. Browse the list with `python3 -B tools/labs.py list`. The labs live in the source checkout and have their own requirements.
