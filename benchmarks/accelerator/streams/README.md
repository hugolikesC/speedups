# When does choosing a stream implementation pay off?

Five applications test a common question. Given a whole job, is choosing a package implementation cheaper than writing a direct Python loop? [The study plan](PLAN.md) fixes the controls, first-use costs and projection. [The examples](examples.py) pair each program with a handwritten implementation.

The [short report](SUMMARY.md) explains how the comparison led to a new option in the public interface. The [results](RESULTS.md) cover all 20 portable and 12 native held jobs per build. After setup the portable planner took 5.02 ms against 8.59 ms for the default configured pipeline on 3.13, and 4.41 ms against 7.80 ms on 3.15. Handwritten Python took 3.52 and 3.50 ms. It won 18 of 20 portable jobs on each build and every first cycle across both sections. Among the five portable tasks, only label cleanup earned back training against Hand in the tested mix, after an estimated 91 or 85 four-job cycles. The dashboard in the native section also showed a positive projected saving on 3.15 alone. The three native tasks exclude compilation and loading, which have separate costs.

The input to a stream is the entire tuple of frames. A local plan can use a few positions in the first and last frames to choose a method. This setup suits a batch of work already in memory. A service that must respond before the last frame arrives cannot use that feature.

Run the commands from `benchmarks/accelerator/streams`. Use standard Python 3.10 or later for the portable checks. No packages, network access or external datasets are required.

## Check and read recorded evidence

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json
```

The first command tests independent answers, schedules, guard thresholds, dispatch, rejected records and the report with synthetic data. Verification regenerates the tasks and expected answers, checks the source lock and record structure and recomputes the group choices from raw calibration logs. The report shows the first four jobs including setup, projections, steady costs and every individual result. A control-to-learned ratio above one favors the learner. Small differences can reflect noise.

## Exercise the pinned implementation

Use a trusted local checkout containing commit `c2f47a1696e646292418e141904b96da8d366939`. The driver reads the package from that commit using local `git archive`, checks the source hashes and imports a temporary copy. For an exported tree, pass `--source PATH` pointing to its `speedups/` package directory containing the matching Python modules and `fused.c`. This option works on the package checks, freezing, measuring and replaying.

```sh
python3 -I -B -S -bb check.py --package
python3 -I -B -S driver.py --check
python3 -I -B -S driver.py --replay py313.json py315.json
```

The package check uses artificial clocks and saved choices. The driver check runs all enabled routes on training samples. Replay restores each recorded profile without recalibrating, reruns every method on each training and held job and checks the ordered answers. It cannot reproduce or authenticate physical clock readings.

For native checks use `check.py --native` or `driver.py --check --native`. Replay automatically builds a fresh temporary extension when the record includes native results. This requires a regular GIL-enabled CPython on macOS or Linux with matching headers and a C11 compiler. The binary hash in the record identifies the original build. Replay checks behavior and source identity across rebuilds.

## Record a new run

The study ships with `sources.json`. When preparing an unregistered copy, create that file once with `python3 -I -B -S driver.py --freeze`. Keep it unchanged across both builds. Every output path must be new.

```sh
PYTHONHASHSEED=591703 python3.13 -B -S driver.py --measure --native --out local313.json
PYTHONHASHSEED=591703 python3.15 -B -S driver.py --measure --native --out local315.json
python3 -I -B -S driver.py --verify local313.json local315.json
python3 -I -B -S driver.py --replay local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out local-results.md
```

Use a quiet machine, sequential processes and regular GIL CPython builds on the same OS and architecture. Leave `-I` off measurement commands so Python sees the hash seed. For a portable-only comparison omit `--native` from both measurement commands. Compilation and loading have their own columns. The native section reruns only the three integer-enabled tasks, and uses the same handwritten and package controls within that section. Results describe these particular synthetic jobs and retained plans. They do not include process startup.
