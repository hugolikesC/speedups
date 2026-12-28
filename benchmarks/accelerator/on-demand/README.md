# Does skipping training help the first report?

The [plan](PLAN.md) asks whether one fresh call to `jobs.first(job)` earns back the cost of describing the calculation. Each held job has eight frames. H calls the application's existing function directly. F builds a stream and calls `first` once. T builds a different stream, generates four examples, tunes and runs one job. Both F and T receive the same existing implementation as their baseline. Neither has an earlier job to absorb setup.

Read **H/F** to compare F with the existing application. Values above one favor F. **T/F** measures a different comparison, against a freshly trained plan. Large savings there can coexist with a loss to the handwritten function. Times include all per-job binding. The primary totals assume an imported library and, in the native section, a loaded extension. The single-use projections also charge for building and loading the extension once.

## What is checked

The study uses the five [stream applications](../streams/examples.py), their independent evaluator and the earlier [registration and replay helpers](../streams/driver.py). The [source lock](sources.json) pins the helpers, package, protocol, jobs and expected replies. Keep the sibling `streams` directory intact.

The input generator's local and churn labels describe how each job was created. The tuner sees a small sample of positions. F uses a different feature. A traffic label does not guarantee either method will recognize it as expected. The driver checks the predicted F route through a separate call with a counted baseline. Each timed F call receives the original function directly. All complete results must match, including type-sensitive fingerprints, ranking ties and exact JSON bytes.

Run from `benchmarks/accelerator/on-demand`. Checking recordings and generating the report require only the local study files and Python 3.10 or later.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json
~~~

The checker uses artificial clocks, tests loss and tie reporting and rejects damaged records. Offline verification checks input and reply identities, order, component arithmetic, calibration samples, guards, decisions, dispatch and saved profiles. It cannot establish the accuracy of physical clock readings.

## Exercise the pinned implementation

Use a trusted checkout containing package revision `1e8057bac7ec49e118de3ab4432e325310bd142d`. Alternatively append `--source PATH` to the commands below. Supply the actual exported `speedups/` directory with the Python modules and `fused.c` from that revision.

~~~sh
python3 -I -B -S driver.py --check --native
python3 -I -B -S -bb check.py --native
python3 -I -B -S driver.py --replay py313.json py315.json
~~~

The first command exercises all report types and training alternatives. The second tests real package calls with synthetic clocks and every possible tuned choice. Use `check.py --package` for the portable version. Replay reconstructs each tune using the original training durations in the pinned tuner's invocation order and checks the same held output again. Replaying records with the native section requires regular GIL CPython, matching development headers and a C11 compiler on macOS or Linux. No new timings are collected during replay.

## Take new measurements

Keep the registered `sources.json`. In an unregistered copy only, create it once using `python3 -I -B -S driver.py --freeze`. Use separate new paths. Run each version sequentially on the same quiet host with a fixed hash seed. The measurement commands use the environment, so omit `-I` on those two lines.

~~~sh
PYTHONHASHSEED=591703 python3.13 -B -S driver.py --measure --native --out local313.json
PYTHONHASHSEED=591703 python3.15 -B -S driver.py --measure --native --out local315.json
python3 -I -B -S driver.py --verify local313.json local315.json
python3 -I -B -S driver.py --replay local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out local-results.md
~~~

Omit `--native` on both measurements for a portable-only comparison. The earlier [baseline comparison](../baseline/PLAN.md) measured training once before four jobs, used different inputs and had its own timing protocol. Do not combine its figures with these single-use observations.
