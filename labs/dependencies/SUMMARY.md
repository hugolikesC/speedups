# A 4.69× speedup on a pipeline with synthetic delays

A slow task should delay the jobs that need its output. In a graph with many branches, a scheduler that waits for an entire level to finish also delays unrelated work. A ready queue removes those extra waits while keeping a hard limit on the number of active workers.

## Where the time goes

Consider nine short stages in sequence. Each stage unlocks one independent long job. A final join needs all nine results. Each stage and the join take one tick. Each side job takes twelve. With nine workers, a level barrier turns the nine long jobs into a sequence, taking **110 ticks**. A ready queue launches a side job and the next stage together. The last branch starts at tick 9, ends at tick 21 and leaves one tick for the join. **22 ticks is optimal** because the longest path takes that long.

Those are exact results from a zero-overhead simulation. With four workers, at least one worker must handle three long jobs between the first stage and the join. That gives a tighter lower bound of 38 ticks. Prioritizing the longest remaining path reaches it. A first-in, first-out (FIFO) queue takes 40 ticks.

## Measured latency

The wall-clock benchmark uses real asyncio tasks with synthetic waits of 4 ms per tick. Each job checks its inputs and the worker limit. A separate evaluator checks the ordered results. Five repetitions rotate the methods. A plain sequential loop uses the supplied topological order. The level baseline refills slots within each level using the same priority as the critical-path scheduler.

On CPython 3.15.3 on macOS arm64, the nine-worker pipeline took a median **102.68 ms** with critical priority, **482.07 ms** with barriers and **101.72 ms** with FIFO. The 4.69× gain over barriers comes mainly from releasing jobs as soon as their inputs arrive. At four workers it took 158.04 ms versus 456.88 ms with barriers and 488.54 ms in the plain loop. The timing includes ordered recovery and setup. Creating the worker and planning took a median 0.145 ms in the nine-worker critical run.

There are costs. With misleading estimates, FIFO took 117.02 ms versus 135.21 ms for critical priority. For a zero-delay graph the plain loop took 1.00 ms versus 2.97 ms for critical priority. On a separate real workload compressing 12 chunks, a specialized two-thread pool took 13.306 ms and the general scheduler took 13.787 ms with the same pool. This comparison excludes one-time plan construction and pool warmup.

## Reducing work and memory

The planner walks backwards to their prerequisites and uses stored declaration ranks to avoid scanning a large graph for a small selection. On a reused 1,921-task plan, selecting 16 jobs took 40.8 µs versus 122.9 µs for a reverse walk with linear filtering. Building the full plan first cost 6.499 ms. Requesting every sink skipped the walk entirely, taking 42.8 µs versus 625.5 µs for a walk that also reuses the plan. When all but one sink were selected, the planner was 11% slower than that reference.

When large intermediate buffers matter, the depth policy prioritizes newly ready consumers. In a separate test, 48 producers each created 64 KiB and a final join gathered ordered digests. With four slots and intermediate release enabled, peak traced Python allocation fell from 3.18 MB under critical priority to 0.30 MB under depth priority. This is a memory saving on that graph. It excludes untraced native memory.

## Reproduce

Run from this directory with Python 3.10 or newer and the standard library. The commands use only local work.

~~~sh
python3 -B check.py
python3 -B bench.py --case pipeline --limit 9 --repeats 5 --unit-ms 4 --json
python3 -B bench.py --limit 4 --repeats 5 --unit-ms 4
python3 -B timeline.py --limit 9 --witness pipeline
python3 -B chunks.py --limit 2 --repeats 5
python3 -B selection.py --repeats 12
python3 -B memory.py
~~~

See [the usage guide](README.md) for cancellation, error handling and ordered recovery, and [the proof](SCHEDULING.md) for the scheduling bound and its assumptions.
