# How many ranked rows do you need?

[Reader’s report](SUMMARY.md) · [All results](RESULTS.md) · [Registered decision](PLAN.md) · [Released interface](../../../docs/columns.md)

With the same 4,096 rows, the automatic method in 0.23.0 finished sooner at 1,025 than 1,024 requested rows when summed across 18 new applications. The new prototype missed its target. It took 14.1% and 10.4% longer than the fastest fixed alternative on the two Python builds. We kept it outside the package.

## Keep the rows fixed

The [earlier study](../rank-route/RESULTS.md) combined tiny prefixes and complete lists. Here every application supplies one tuple of 4,096 rows and a sequence of twelve limits. For example, asking for rows 1–65 rather than 1–64 can change the work performed for all 4,096 items. Asking for 1,025 instead of 1,024 can change which released implementation handles a call.

[Width](width.c) is an experimental CPython extension in this directory. For at most 64 results and at most one quarter of the input, it tracks leading candidates and any further ties at the cutoff. Otherwise it orders all the primary keys. Eligible integer keys can use a stable radix sort. Other cases can use a stable merge. The secondary key is needed only within primary ties that can contribute to the answer. The original position breaks final ties. See the [contract and checks](stress.py).

The [frozen study](https://github.com/hugolikesC/speedups/commit/8ee0c434eefe2063c10231413d083849f6f1eab1) includes both the candidate and all [case identities and reference orders](jobs.json). The 18 independent applications determine the result. The other 99 show how it travels. Both sets are synthetic. Each version ran on the same Apple Silicon computer. Total time here means a sum of per-job medians. Neither process launch nor import is measured.

## Check the original observations

Run these commands in this directory of a complete checkout. They use the Python standard library. The driver reconstructs all the workloads and expected positions and checks every registered observation. The second command reproduces the entire report. The last command exercises a Python reference, including invalid arguments and callback behavior. These commands can detect internal inconsistency. They cannot authenticate the clock.

```sh
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
python3 -IBS stress.py
```

## Test a local build

Use a regular GIL-enabled CPython 3.10 or newer with a C compiler and headers on macOS or Linux. Keep the build outside the checkout. This checks the native implementation even without the released package installed.

```sh
out=$(mktemp -d)
python3 -IBS build.py --out "$out"
python3 -IBS -X dev -bb stress.py "$out"/_width*.so
```

The storage cost can include two full entry arrays for a wide request. The supported sources are zero-based tuple fields or pure, total functions that may safely be skipped. Each observed key column has one exact type among `int`, `str` and `bytes`. Never depend on a secondary callback for a side effect.

## Repeat the timed comparison

The timing path checks the native images against the [original 0.23.0 installation](../rank-route/README.md). A different Python build or module image may fail the identity check. Make a separate checkout with matching interpreters and wheels. Preserve the published evidence elsewhere before moving `py313.json`, `py315.json`, both `modules*.json` and `jobs.json` out of the **copy**. Keep the previous study intact. Set `PY313` and `PY315` to the two environment executables. Build, register, freeze and rehearse before collecting any new times.

```sh
b=$(mktemp -d)
"$PY313" -IBS build.py --out "$b/313"
"$PY315" -IBS build.py --out "$b/315"
"$PY313" -IB driver.py register --bin "$b/313"
"$PY315" -IB driver.py register --bin "$b/315"
python3 -IBS driver.py freeze
"$PY313" -IB driver.py rehearse --bin "$b/313"
"$PY315" -IB driver.py rehearse --bin "$b/315"
```

Save the new plan and module identities. Time each interpreter on its own, then check the new records.

```sh
"$PY313" -IB driver.py trial --bin "$b/313"
"$PY315" -IB driver.py trial --bin "$b/315"
python3 -IBS driver.py verify
python3 -IBS tables.py > RESULTS.md
```

A repeat uses the same cases. A changed strategy needs independent workloads for confirmation.
