# A ready queue cut pipeline time from 482 ms to 103 ms

A slow job must delay its consumers. Unrelated jobs can also stall if the scheduler waits for a whole level to finish before starting the next. A ready queue removes that extra wait. As soon as a worker slot opens, any job with all its inputs available can start.

## Why the overlap matters

Consider nine stages in sequence. Each stage takes one tick and releases a separate 12-tick job. A final one-tick join needs all nine results. A barrier between levels makes the long jobs run one after another, costing **110 ticks**. With nine workers and a ready queue, each stage can overlap earlier long jobs. The last long branch starts at tick 9, finishes at tick 21 and leaves one tick for the join. The longest chain requires all **22 ticks**, so no schedule can finish sooner.

These are exact results from a simulation with instant dispatch. With four workers, at least one worker must fit three long jobs between the first stage and the join. That raises the lower bound to 38 ticks. Starting the ready job with the longest estimated path remaining reaches 38. A first-in, first-out queue (FIFO) takes 40.

## What the clock measured

The benchmark runs real asyncio tasks with synthetic waits of 4 ms per tick. Every worker checks its inputs and the concurrency limit. An independent evaluator checks the results in declaration order. Five repetitions rotate the methods. Even the barrier policy refills slots within a level and uses the same critical-path priority.

In one run on macOS arm64, nine workers took a median **102.68 ms** with critical priority, **482.07 ms** with barriers and **101.72 ms** with FIFO. The 4.69× gain over barriers came mainly from earlier release. At four workers, critical priority took 158.04 ms against 165.83 ms FIFO, 456.88 ms with barriers and 488.54 ms in a serial async loop. Timings include setup and ordered results. Worker creation and planning took a median 0.145 ms in the nine-worker critical run.

With misleading estimates, FIFO took 117.02 ms versus 135.21 ms with critical priority. With zero delay, the direct async loop still yields at every job. It took 1.00 ms against 2.97 ms for critical priority. On a separate compression workload using 12 chunks and two threads, a specialized pool took 13.306 ms against 13.787 ms with critical priority. That test excludes building the plan and warming the pool.

## Doing less work

If only a few outputs matter, the planner traces their inputs backwards. On a reused 1,921-job plan, selecting 16 jobs took 40.8 µs against 122.9 µs for a reverse walk with linear filtering. Building the full plan cost 6.499 ms. Asking for every final output allows immediate reuse. Selecting all but one was 11% slower than the reference in that sample.

The [selection challenge](CHALLENGE.md) timed eight requests for 280 of 288 outputs on a prebuilt plan. Removing unused branches took 2.170 ms versus 3.480 ms for a full linear pass over the same topology. For four outputs on this 1,061-job graph, the original planner took 0.320 ms versus 2.880 ms for removal. These measurements cover selection alone.

Memory can also guide the choice. With 48 producers returning 64 KiB each and four slots, giving newly ready consumers priority cut peak traced Python allocations from 3.18 MB to 0.30 MB. Both runs released intermediate values. The figures exclude the plan and untraced native memory.

## Reproduce

Run from this directory with Python 3.10 or newer and the standard library.

~~~sh
python3 -B check.py
python3 -B bench.py --case pipeline --limit 9 --repeats 5 --unit-ms 4 --json
python3 -B bench.py --limit 4 --repeats 5 --unit-ms 4
python3 -B timeline.py --limit 9 --witness pipeline
python3 -B chunks.py --limit 2 --repeats 5
python3 -B selection.py --repeats 12
python3 -B memory.py
python3 -B challenge.py
~~~

See [the guide](README.md) for cancellation and recovery, and [the proof](SCHEDULING.md) for the scheduling bound and its assumptions.