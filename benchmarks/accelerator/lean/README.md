# Seven ways to answer one local catalogue request

[Study plan](PLAN.md) · [Registration](sources.json) · [Results](RESULTS.md)

The two new options are the [standalone Python helper](../../../examples/blocks/BLOCKS.md) and [reduced-import native launcher](../../../examples/lean-native/lean_native_from_wheel.py). The study runs all seven methods in separate interpreters on the same files. It requires no installation.

## Verify an archive

Use Python 3.10 or later from `benchmarks/accelerator/lean` in a trusted full source archive. Keep the sibling [no-install](../no-install/) and [new-install](../new-install/) study code and the five referenced example scripts in place. The following checks need only the standard library. They regenerate the 28 input and answer digests, verify source hashes and pairings, check both timing records and reproduce the exact report bytes. They never load a wheel.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --check RESULTS.md
```

## Replay on arm64 macOS

Use regular arm64 CPython 3.13 and 3.15, a private temporary directory that permits extension loading and three trusted local [0.21.0 wheels](https://github.com/hugolikesC/speedups/releases/tag/v0.21.0). Keep the original filenames and use regular files. Set the first path below to the directory containing the wheels.

```sh
w=/absolute/path/to/local/wheels
pure="$w/speedups_lab-0.21.0-py3-none-any.whl"
w313="$w/speedups_lab-0.21.0-cp313-cp313-macosx_11_0_arm64.whl"
w315="$w/speedups_lab-0.21.0-cp315-cp315-macosx_11_0_arm64.whl"
python3.13 -I -B -S driver.py --replay py313.json --pure "$pure" --wheel "$w313"
python3.15 -I -B -S driver.py --replay py315.json --pure "$pure" --wheel "$w315"
```

Replay checks all 196 replies per build without collecting study times. For a short functional check use `--smoke` in place of `--replay py313.json` or `--replay py315.json`. It runs the seven arms on the first seed’s two small jobs. None of these checks is a prerequisite for independent measurement.

## Collect a new pair

Keep the system quiet and run one build at a time. Supply new output filenames.

```sh
python3.13 -I -B -S driver.py --measure --pure "$pure" --wheel "$w313" --out trial313.json
python3.15 -I -B -S driver.py --measure --pure "$pure" --wheel "$w315" --out trial315.json
python3 -I -B -S driver.py --verify trial313.json trial315.json
python3 -I -B -S tables.py trial313.json trial315.json --out trial.md
```

The original registration command was `python3 -I -B -S driver.py --freeze "$pure" "$w313" "$w315"`. It creates a new `sources.json` only when one is absent. The published registration already pins every wheel and application script. A consistent record confirms the inputs and reported arithmetic. Assess the provenance of the timings separately.
