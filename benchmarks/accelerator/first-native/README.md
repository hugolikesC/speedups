# Does native execution help on the first call?

Read the first-observation rows for **frame, D/N** in [the results](RESULTS.md) before the median rows. D runs the original direct Python control. N starts a fresh checked native job. Both methods use an already running interpreter. The next table shows how the comparison changes if that caller must also load or compile the extension. An application-specific solution can still be faster than either method.

The [plan](PLAN.md) fixes the callbacks, timings, five methods, new seeds and handling of missing observations. The [lock](sources.json) covers all 792 cases, the original 99-application suite, the comparison code and both package snapshots. The raw records keep every order and outcome for [Python 3.13](py313.json) and [Python 3.15](py315.json).

## Check the published evidence

Run from this directory with Python 3.10 or later and keep the surrounding `benchmarks/accelerator` tree in place.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json
~~~

These commands work from a source archive without local Git history or a compiler. The first uses synthetic durations to check order balance, errors, first-call handling, exact projections and record rejection. The second validates both record envelopes, rechecks the locked sources, regenerates every input and oracle answer and checks the recorded schedules and costs. The last renders the report. It also accepts `--out NEW.md`. The package snapshots are identified by their hashes in these checks. A valid record cannot authenticate physical timings.

## Execute the code locally

Use a trusted checkout containing the two commits named in the [protocol](PLAN.md). The driver reads only local Git objects. It can instead read exported `speedups/` directories with `--old-source PATH --new-source PATH`. Both routes verify the source bytes before importing either snapshot. Execution requires regular GIL-enabled CPython on macOS or Linux, matching headers and a C11 compiler. It builds two temporary integer extensions. No recorded binary is loaded.

~~~sh
python3 -I -B -S driver.py --check --only A B C
python3 -I -B -S driver.py --check
python3 -I -B -S driver.py --replay py313.json py315.json
~~~

Checking runs all five methods once per selected case. Replay regenerates the first round of each case and checks that failure records agree. It runs all five rounds for a case with any recorded failure. Neither command collects new timings.

## Collect a new pair

Use the registered sources. Only a new study without a lock needs `python3 -I -B -S driver.py --freeze`. Choose new output filenames. On the same quiet host use separate processes, in order.

~~~sh
PYTHONHASHSEED=691817 python3.13 -B -S driver.py --measure --out local313.json
PYTHONHASHSEED=691817 python3.15 -B -S driver.py --measure --out local315.json
python3 -I -B -S driver.py --verify local313.json local315.json
python3 -I -B -S driver.py --replay local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out local-results.md
~~~

The first frame and the complete job overlap. Each method receives a separate copy of the application module for that case. The imports, interpreter and machine are shared. The single build and load costs are especially sensitive to earlier activity and remain separate from per-job measurements.
