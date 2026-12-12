# Choosing how many I/O jobs to run at once

Parallel workers can hide I/O delays, but an overloaded device may refuse extra work. When each worker doubles its wait after a refusal, the final retries can outlast the useful work. An adaptive pool overlaps independent operations and backs off when the resource signals congestion.

96 operations took **57.927 ms** with adaptive admission and **261.609 ms** with sixteen independent workers. That is a 4.52× speedup for the complete batch. The device declined five attempts from the adaptive pool and 62 from the independent workers. Every method completed all 96 jobs in every repetition. All 7,776 output digests matched.

The device could handle five operations at once. A plain five-worker loop finished in 49.383 ms and the same pool fixed at five finished in 53.758 ms. Starting conservatively with four independent workers took 57.811 ms. Serial execution took 250.716 ms. Four workers and the adaptive pool were effectively tied. Use a fixed width when a reliable capacity limit is known. Adaptive admission is useful when choosing too high a width is costly and the limit is uncertain.

## What was timed

These are real wall-clock measurements on CPython 3.15.3 with a synthetic device. Each admitted job requested a 2 to 2.5 millisecond wait on the event loop and computed SHA-256 on a small byte string. The same job received the same modeled delay in each policy. Excess attempts were declined immediately. Both strategies honored the delay hint and doubled the local delay after each refusal, starting at 2 milliseconds and stopping at 250 milliseconds. The limit was twelve attempts per job.

The figures are medians of nine runs per policy with rotating order. The clock included creating workers or the controller and pool, admission, waits, retries, delivery and teardown. Constructing the fixed inputs and mock device, starting the event loop and checking results against direct checksums were outside the measured interval. The controls use bounded workers sharing an iterator, so their cost does not include creating a task for every input. The adaptive samples ranged from 57.1 to 196.3 ms. Timer resolution, load and the resource's actual response to contention can change the result.

Rerun these standard-library checks and timings from this directory.

```sh
python3 -B check.py
python3 -B bench.py --mode setup --jobs 256 --repeats 5 --json
python3 -B bench.py --mode contention --jobs 96 --repeats 9 --max-attempts 12 --seed 17 --json
```

## How the pool makes progress

The adaptive run starts with four active slots, up to sixteen. With four slots, four successes earn a fifth. Five more earn a sixth, and so on. A refusal halves the limit, with a floor of one. All older in-flight attempts belong to the previous group. They can extend the common cooldown but cannot cut the limit again. Retrying jobs release their active slots. Ordinary failures are terminal because repeating an operation may be unsafe.

Independent rolling budgets can limit starts and reserved work, such as bytes. The scheduler can return unused capacity after a read finishes. A cumulative index finds when enough charges expire without scanning every older charge. A weighted queue gives each tenant turns and limits how often smaller jobs can pass a waiting large job. Cancellation retains a running slot through cleanup. Both synchronous and asynchronous input streams can be consumed with bounded buffering.

Creating and closing an empty pool on a running event loop took 66 µs including one yield, the median of five batch averages over 256 pools. In a separate five-run wall-clock experiment, 96 immediate returns with no waiting took 0.022 ms serially and 2.978 ms through the adaptive pool. Run `python3 -B bench.py --mode overhead` to check your environment. The virtual experiments in [README.md](README.md) skip time deliberately and measure policy behavior only. For an ordinary filesystem example, run `python3 -B file_example.py`.
