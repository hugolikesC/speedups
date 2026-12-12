# Fresh interpreters and deferred imports

[Results](RESULTS.md) · [Design and reproduction commands](PLAN.md) · [Summary](SUMMARY.md) · [Package guide](../../docs/imports.md)

This trial compares a [preserved eager initializer](eager.py) with deferred imports in otherwise identical copies of the package at measurement time. The command below regenerates the original comparison using the two stored records. Run from this directory.

```sh
python3 -B trial.py --report py313.json py315.json
```

The original records contain hashes of the files available when the study was run. Later releases include more modules and native sources. The `--verify` option also checks the current source tree, so use it with matching sources or with fresh local measurements. The reporting option checks that the two stored observations describe matching sources, schedules, answers and runtime conditions.

To check the current checkout in a fresh process, run the quick command from this directory. It exercises the workloads and comparisons. Its timings have too few observations to substitute for the full trial.

```sh
python3 -B trial.py --quick
```

Related measurements include [complete dashboard exports](../pipeline/accelerated/startup/PACKAGE.md) and [reusing a prebuilt query engine](../requests/native/startup/load/RESULTS.md).
