# Joining the three general optimization panels

Run in this directory in a **trusted** source checkout with ordinary GIL CPython 3.13 or 3.15. The cross-checker calls the published verifiers, which execute the submitted Python methods. It takes no timings. The small tests use invented numbers, temporary module bindings and simulated verifier responses. They never read the actual records or submissions.

~~~sh
python3 -I -B -S -bb check.py
PYTHONHASHSEED=280173 python3 -B -S report.py > RESULTS.md
PYTHONHASHSEED=280173 python3 -B -S report.py --check RESULTS.md
~~~

The report reads the following evidence by default.

* [Author register](../TABLES.md) via `tables.build()`, including the original replays, programs/CODE/py313.json and py315.json and any declared failures.
* [Challenge](../challenge/PLAN.md) via `driver.locked()`, `driver.verify(..., replay=True)` and `summary.group`, using challenge/CODE/py313.json and py315.json.
* [Fresh applications](../outsiders/PLAN.md) via `trial.inventory`, `trial.verify` and `tables.medians`, using outsiders/sources.json and outsiders/py313.json and py315.json. The default verification recomputes all methods once per job and repeats the full schedule for failures after warmup. It excludes the first recorded call from the median.

If the last panel has split recordings, supply all of them in the same order on both calls with `--batches ../outsiders/parts/*.json`. The files must be inside the outsiders directory. Each build must have a consistent split and disjoint coverage. The verifier checks the manifest and batch assignments. Any absent slots are counted as missing. Check that the intended files are listed under Evidence before interpreting that count. Use the same hash seed for verification as for measurement.

## How to read the output

Start with the cumulative survivor count. The [plan](PLAN.md) gives the exact gates, treatment of missing and wrong answers, seed weighting and consistency ranking. Each complete candidate has 40 matched ratios across both builds, with 28 ordinary and 12 adverse. The row for a code links each panel to its folder. Unscored entries remain in the register. The lowest ratios and their controlling methods surface counterexamples, including on panels where a code failed for a different reason.

All eligibility and ordering use integers and rational products. Display uses the screen's six-place integer root routine. A displayed 1.000000 can mean a tiny win, a tie or a tiny loss. The gates printed for each build take precedence. Raw times are never divided across panels or applications.

A rejected record, seal or source mismatch is an error. Treat output from a failed command as unusable. An exception or mismatch **recorded by a valid panel** is evidence of an unavailable comparison and stays in the output. The distinction matters when a fast control was absent or failed to compute the same answers. Platform metadata and matching checksums do not authenticate the machine or measurements.
