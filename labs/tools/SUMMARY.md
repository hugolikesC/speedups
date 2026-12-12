# Do the work once, deliver every result

Several panels on an inventory screen need the same stock count. Reads can share a result until a reservation changes the count. Then the next read must run again. The dispatcher overlaps independent jobs and delivers a separate result for each job in submission order.

## How much time can reuse save?

The largest gain came from 80 local requests for four values. Each simulated operation waited 2, 3, 5 or 6 ms. Four calls supplied all 80 results, a deliberately high 95% duplication rate. The table gives median wall times in milliseconds over five trials on Python 3.15.3.

| Method | Calls | Coroutines | Threads |
|---|---:|---:|---:|
| Direct serial loop | 80 | 368.149 | 394.835 |
| Bounded parallel execution | 80 | 85.856 | 100.353 |
| Group identical requests, then run in parallel | 4 | 6.247 | 7.408 |
| Dispatcher with reuse and priority | 4 | 6.918 | 8.074 |

Coroutine dispatch was **53.2× faster than the serial loop and 12.4× faster than bounded gather**. Threaded dispatch achieved 48.9× against its loop and 12.4× against its pool. The specialized dictionary approach was faster in both cases. It works well for independent, hashable requests with stable results.

All parallel methods allowed four simultaneous calls. Priority scheduling used exact delay estimates to start longer jobs first. Poor estimates can erase scheduling gains. The two runs took place under different system loads. The waits were simulated locally. No network service was contacted.

For a CPU task, 48 queries selected the closest eight rows from a 1,024-row catalog by weighted distance. Four queries were distinct. The direct loop took 6.399 ms, single-worker dispatch with reuse took 0.897 ms and a keyed loop took 0.565 ms.

## When is sharing safe?

Only functions registered as pure can overlap. Reuse requires the same outcome for equal inputs throughout a stable interval, including errors. The key includes function name, version, scope, namespace, environment, order policy and resolved arguments. Full byte comparisons distinguish booleans, integers, floats and signed zero. Dictionary order matters by default.

Jobs can read fields from earlier results. Each job must pass its own prerequisites before sharing work. An unmarked or exclusive operation waits for prior jobs, runs alone and clears the reuse table. Failed prerequisites block dependent jobs. Any error prevents subsequent writes. Keep external data stable between writes and use separate batches for different permission domains.

## Where direct execution wins

The median time to prepare the 80-job workload was 0.603 ms over 31 trials. Setup includes validation, snapshots, keys, graph construction and the ready queue. Threaded benchmarks include job creation, worker startup and execution. For 64 unique requests with no delays the direct loop took 0.048 ms and threaded dispatch with reuse took 1.577 ms.

The [workflow challenge](CHALLENGE.md) tests a fixed single-worker plan with fresh prices. Five batches of 258 jobs with dense dependencies took 25.169 ms with ordinary dispatch, 7.457 ms with a precompiled schedule and 5.507 ms after recognizing equivalent result bindings. These totals include preparation. A direct implementation specialized for successful invoices took only 0.531 ms. With unique products the extra binding optimization lost to the simpler plan. Even 28 duplicate calls out of 32 failed to pay for encoding a 16 KiB integer on every cheap lookup.

## Reproduce

Use Python 3.10 or newer with the standard library. Run these commands from this directory.

~~~sh
python3 -B check.py
python3 -B bench.py --repeat 5 --workers 4 --scale 1
python3 -B bench.py --asyncio --repeat 5 --workers 4 --scale 1
python3 -B bench.py --setup --repeat 31 --case hot --case tiny --case cpu
python3 -B challenge.py
~~~

Add `--json` to a `bench.py` command for raw timings. The [README](README.md) includes worked examples, the error policy and the full workload tables.