# Standalone experiments

Each folder includes its own implementation, correctness checks, workload generator and benchmark. Use these from a source checkout. They are independent of the installable package.

| Lab | What it accelerates | Default run |
|---|---|---|
| [clock](clock/README.md) | Repeated modular counter updates and ordered phase schedules | Python, optional C++17 |
| [delta](delta/README.md) | Exact versioned log updates and binary document patches | Python 3.10+ |
| [dependencies](dependencies/README.md) | Async pipelines that start a job when its own inputs are ready | Python 3.10+ |
| [evaluation](evaluation/README.md) | Incremental scores, ranked measures and text comparisons | Python 3.10+ |
| [orbits](orbits/README.md) | Iterated integer maps and summaries of packed bit sequences | Python 3.9+ |
| [tools](tools/README.md) | Parallel function batches with dependency tracking and exact reuse | Python 3.10+ |

From the repository root, run a single experiment or omit its name to run all of them.

~~~sh
python3 -B tools/labs.py list
python3 -B tools/labs.py check clock
python3 -B tools/labs.py bench clock
~~~

The runner uses a separate process per experiment. The [catalog](catalog.json) records its options. The runner favors short checks and benchmarks when available. Each lab guide describes the complete measurements and any native dependencies. Run those longer experiments on an otherwise idle machine when comparing timings.

A lab may measure construction, warm queries, bytes stored, calls avoided or a simulated schedule. Compare times only for the same task and output. A shorter schedule in a simulator is a prediction. Only measured wall time reflects how long a particular machine took to finish.
