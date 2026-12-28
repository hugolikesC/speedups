# What does a saved decision cost?

This small study compares calling a reference, keeping a tuned plan alive, restoring its choices into a fresh plan and training again for each job. It uses three portable tasks including a strong built-in string operation, a grouped byte transformation and a watched price calculation.

The [short report](SUMMARY.md) follows each example from training through reuse. The [paired results](RESULTS.md) show why the original function belongs in this comparison. Loading a saved choice took a median 6–9 microseconds from memory across the six task and runtime pairs. Including the first fit and save, the sensor mix needed four cycles of four jobs to repay setup with ready training examples. Header conversion and mixed pricing never recovered setup at the measured rates. Pricing had been trained only on repeat requests. Its choice became costly when turnover increased.

The [plan](PLAN.md) defines all costs and inputs. A saved choice can help when the original plan is unavailable. The measurement starts inside a running interpreter with the profile already in memory. It says nothing about interpreter startup or disk latency.

Run from `benchmarks/accelerator/profiles` in a trusted checkout. Python's standard library suffices.

## Check the evidence

```sh
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --out local-report.md
```

These commands need only the study files, lock and recordings. They verify source and job identities, recompute independent reference answers, reconstruct every calibration choice, validate the profile format and render per-job and repeated-mix results. A break-even of five cycles means running the complete declared mix five times. Per-job break-even counts individual calls.

The following commands use local Git history to read package commit `be1db0b9b3d4fd107815440a4cdd51e8c06e6c3d`. They check all Python source hashes and import a temporary package. There is no checkout change, network request or installation. Without local history, add `--source DIR` with the directory containing the pinned `speedups` Python files, including `accelerator.py`.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --check
python3.13 -I -B -S driver.py --replay py313.json
python3.15 -I -B -S driver.py --replay py315.json
```

The checks use simulated clocks. Replay reuses recorded calibration durations to reproduce each choice, including fresh fits with differing decisions. It checks exact output and loads the original saved bytes. It cannot authenticate elapsed times.

## Record another comparison

Use one quiet machine and regular GIL CPython, sequentially. Measurement omits `-I` to allow the fixed hash seed. Keep the published lock and use fresh paths.

```sh
PYTHONHASHSEED=970133 python3.13 -B -S driver.py --measure --out local313.json
PYTHONHASHSEED=970133 python3.15 -B -S driver.py --measure --out local315.json
python3 -I -B -S tables.py local313.json local315.json --out local-results.md
```

Only initial enrollment needs `python3 -I -B -S driver.py --freeze`. The recording stores exact profile text under `data.rows.<task>.profile`. Encoding that string as ASCII recovers the original bytes. A profile binds decisions to method names and an application revision. The caller remains responsible for supplying equivalent implementations and grouping and for refreshing stale decisions.
