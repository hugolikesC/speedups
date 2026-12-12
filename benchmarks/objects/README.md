# Checked encoding of changing dictionaries

[Plan](PLAN.md) · [Choice](CHOICE.md) · [Measured times](RESULTS.md) · [16-process comparison](repeat/RESULTS.md) · [How to use the writer](../../docs/fastobjects.md)

The original [fixed-label comparison](../pipeline/accelerated/libraries/RESULTS.md) included rearranging values into sorted pairs. Here every encoder gets the ordinary dictionary directly. The [selected writer](A/README.md) checks a flat scalar contract and builds complete UTF-8 bytes in insertion order. It won 16 of 22 new streams against direct orjson. [Rebuilding the inputs](repeat/PLAN.md) changed the margin, and warming them reversed the overall result. Three separate [exports of project records](project/README.md) favored the selected writer on all three clocks in the repeat.

## Regenerate without extensions

Run from this directory with Python 3.10+. The checks rebuild all workloads, check fingerprints, protocol, selection, response bytes of the reference and stored measurements. They require no third-party packages and do not execute native binaries.

```sh
python3 -B trial.py --verify development.json test.json project.json
python3 -B tables.py
python3 -B repeat/tables.py
```

## Check the candidates and repeat locally

Use a trusted GIL-enabled CPython and compiler. The first command builds A, B and E in temporary storage and also checks D and H against the [independent audit](G/README.md). The [extra character coverage](edges/README.md) tests every Unicode scalar and recovery from failed calls.

```sh
python3 -I -S -B -bb trial.py --audit
```

To replay the complete byte comparisons and measure again, use CPython 3.13 with matching development headers. The two external encoders are optional comparison tools. Install them only in a separate benchmark environment. The [orjson project](https://github.com/ijl/orjson) and [UltraJSON project](https://github.com/ultrajson/ultrajson) describe their general interfaces.

```sh
python3 -m pip install orjson==3.13.0 ujson==5.13.0
python3 -B trial.py --replay development.json test.json project.json
PYTHONHASHSEED=280173 python3 -B trial.py --measure test --out local.json
python3 -B repeat/paired.py --measure repeated.json
python3 -B repeat/paired.py --verify repeated.json
```

Use new names for local measurements. The [repetition protocol](repeat/PLAN.md) keeps the same implementation and separates the cost of encoding freshly decoded and previously used data from decoding plus encoding. All stored times come from one machine.
