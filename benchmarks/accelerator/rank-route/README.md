# Choose a ranking method before reading any rows

[Short report](SUMMARY.md) · [All medians and losses](RESULTS.md) · [Sensitivity to the job mix](MIX.md) · [Precommitted plan](PLAN.md) · [API](../../../docs/columns.md)

The package can use one engine for a short prefix and another for a long list. The choice uses just the input length and requested count. With at least 256 rows and a full order or a limit above one quarter of the rows, it groups by the primary key. Otherwise it uses the compiled column method. No pilot runs or stored answers enter the decision.

## Which call should I use?

* With mixed request sizes on records already in memory, start with `Accelerator.from_bundled().rank_columns`. In these 99 new applications it took about 27% less time in total than the quickest single fixed alternative on each build.
* With a consistently short prefix, try `speedups.columns.rank_columns_bundled` directly. It took less total time on both first-16 panels. For a fixed full ordering, try `speedups.order.rank_bundled` with prepared `operator.itemgetter` keys.
* If one application dominates, test it on its own. On the [walking trail](new/BP.py) a full list took nearly three times as long with the automatic choice as with the column method. The total and the most frequent winner need not agree.

The trial used the released [0.23.0 wheels](https://github.com/hugolikesC/speedups/releases/tag/v0.23.0). We [published the rule and plan](https://github.com/hugolikesC/speedups/commit/3090792dd7fee08d8e7d49c169176ea9785bd187) before commissioning the 99 applications. We then [fixed all 297 jobs and schedules](https://github.com/hugolikesC/speedups/commit/c4aeb09303a7d1a5bf14d10004174f74c02c1b11) before starting the timers. Each application supplied its own natural request. The separate short and full panels use different rows. Only the natural requests determine the outcome. The later [sensitivity checks](MIX.md) are exploratory.

## Check the record offline

From this directory in a complete checkout, use Python 3.10 or later. This command verifies the original source inventory, rebuilds all 297 jobs, checks the raw archives and regenerates both reports. No wheel, compiler, network or Git history is required.

```sh
python3 -IBS ../../../tools/check_accelerator.py --rank-route
```

The recorded wheel contains the 56 Python and C files present in 0.23.0. The verifier copies those files into a temporary checkout. It uses the [original accelerator](../../archive/accelerator_023.py) and checks all 56 digests against both records. The study driver, schedules and results are unchanged. Running the driver directly in a newer package tree rejects the different source inventory, as intended.

The [job file](jobs.json) has source hashes, input identities and expected positions. The order of each row in [py313.json](py313.json) and [py315.json](py315.json) is given by that job's matching round. Times are in nanoseconds. Passing the checks confirms internal agreement. It cannot authenticate a stopwatch.

## Collect a new session

Use the [original release](https://github.com/hugolikesC/speedups/tree/3090792dd7fee08d8e7d49c169176ea9785bd187/speedups) for the contents of the speedups directory. In a new copy of the study and its surrounding checkout, move the two module records, the two timing archives and `jobs.json` into a separate evidence folder first. The original installations use clean virtual environments with matching standard arm64 CPython 3.13.18 and 3.15.3, the corresponding native wheels, and no working directory on the import path. Point `PY313` and `PY315` at those Python executables.

```sh
"$PY313" -IB driver.py register
"$PY315" -IB driver.py register
python3 -IBS driver.py freeze
"$PY313" -IB driver.py rehearse
"$PY315" -IB driver.py rehearse
```

Preserve all registrations and the new job file before timing. Run each build by itself. Every call checks its result outside the timer.

```sh
"$PY313" -IB driver.py trial
"$PY315" -IB driver.py trial
python3 -IBS driver.py verify
python3 -IBS tables.py > RESULTS.md
python3 -IBS mix.py > MIX.md
```

A new run on the same applications is a repeat. An independent test of a changed rule needs new cases.
