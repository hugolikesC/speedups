# A fresh Python process and a checked calculation

[Comparison](RESULTS.md) · [Decision rule](PLAN.md) · [Public guide](../../../../docs/rounded.md) · [Source at measurement](https://github.com/hugolikesC/speedups/commit/81f522c5b79be7a07650af0ed2474fff20e004c7)

The inputs are 24 [application formulas](../forms). Call each formula on a named dictionary in a running interpreter, then read the same values as JSON in separate Python processes. Every process returns one integer. The loop script contains only the application-specific direct function. The typed script converts the dictionary to coefficients. The expression script checks the source as data. The controller gets the application-specific code from the trusted repository. It never runs a program supplied in the JSON file.

Each launch uses an isolated interpreter with site initialization off, an empty bytecode directory and writes disabled. This measures a configuration without saved Python bytecode, including for the imported standard library. An ordinary installed program may have cheaper imports. Filesystem and platform caches are uncontrolled. Reuse of previously computed answers is absent in both experiments.

From this directory in a trusted checkout, check the existing observations using Python 3.10 or later.

```sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
```

For new measurements, run the commands below with an empty destination. The published passes used CPython 3.13 and 3.15 respectively. The controller will start over a thousand child processes.

```sh
work=$(mktemp -d)
for group in call launch; do
    for turn in 1 2; do
        python3 -IBS -bb timeit_app.py "$group" --turn "$turn" --dest "$work/$group-$turn.jsonl"
    done
done
```
