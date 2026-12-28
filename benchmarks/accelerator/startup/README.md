# Does the accelerator save time on its first batch?

The [first-result tables](RESULTS.md) show all 13 cases, including both direct controls, raw timing differences and the old tuning workflow. From process launch with package sources, the new path beat direct Python on 4 cases on each interpreter. The clearest win was the largest repeated label batch. For 65,536 inputs the direct medians were 87.21 and 81.57 ms, and the new medians were 60.05 and 57.59 ms. It won all eight paired trials on each build in that case. The unique and cheap inputs show why a first-use gain depends on the work.

Read the [registered plan](PLAN.md) first. The direct control D and the noise control C call the same Python code. M uses `map_once`. T builds and trains the older stream planner with that direct function as its baseline. A fresh process serves exactly one held batch, then checks its result. The clock starts before the parent launches Python and stops upon a one-byte signal after the entire reply is ready. The worker waits for an acknowledgment before serializing its output. A second clock inside the worker covers just the first call after imports and reading the batch, including setup for T.

The label example normalizes Unicode, folds case and cleans whitespace. The integer example adds one. The workload generator supplies already prepared files so that the first call pays for reading and decoding its inputs without paying for the synthetic generator. The extra training files are read only by T. Compare the same case, interpreter, clock and bytecode condition. Ratios above one favor M. The D–C gap provides context for small differences.

## Check existing records

Run from `benchmarks/accelerator/startup` with Python 3.10 or newer. The following use only the standard library and this directory. They need no Git history, installed package or compiler.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json
~~~

The checks cover input separation, fingerprints, treatment orders, nested clock consistency, training decisions, missing results, malformed records and report arithmetic. [The source lock](sources.json) contains the package and script fingerprints, job descriptions, expected outcomes and exact schedule. Verification cannot prove that a clock reading reflects real elapsed time.

## Exercise the code

Use a trusted checkout with both commits in local Git history. The driver exports only the Python files in `speedups/` and checks their fingerprints. It then creates isolated source and bytecode trees for each package. To supply exported package directories instead, append `--new-source PATH --old-source PATH` to the driver command. Each path must point at the actual `speedups/` directory containing its Python modules.

| Method | Commit |
| --- | --- |
| M | `56871298ce456e170d211f638d7f6afc372f2138` |
| T | `cf4c1469c532f4f8c9d19a4b9643ad40b4b1e4a1` |

~~~sh
python3 -I -B -S driver.py --check
python3 -I -B -S driver.py --replay py313.json py315.json
~~~

The first command exercises every case, both package conditions and both possible T choices with synthetic clocks. Replay launches every registered child again and substitutes the original sample durations in the tuner's measurement order. It checks all outputs, decisions and training logs. Both commands disable timing. These commands require regular GIL CPython on macOS or Linux. The source lock ships with the study. To create it in an unregistered copy, run `python3 -I -B -S driver.py --freeze` once.

## Measure locally

Use regular GIL CPython 3.13 and 3.15 on the same quiet machine. Run one measurement at a time. Keep the registered files unchanged. Choose new output paths.

~~~sh
python3.13 -I -B -S driver.py --measure --out local313.json
python3.15 -I -B -S driver.py --measure --out local315.json
python3 -I -B -S driver.py --verify local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out local-results.md
~~~

Each recording launches 832 short-lived interpreter processes. The driver sets the worker hash seed and disables site imports and bytecode writes. Package bytecode files in the secondary condition are compiled beforehand. The first condition includes Python source compilation at import. Ordinary operating system file caches and standard library bytecode may already be warm. Neither condition measures installing a package, restarting a machine, real service traffic or sending the answer over a network.
