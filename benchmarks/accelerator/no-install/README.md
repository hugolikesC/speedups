# First answer with no installation

[Study plan](PLAN.md) · [Results](RESULTS.md) · [Registration](sources.json)

The same application starts from local files five different ways. See the [single Python file](../../../examples/drop-in/speedups_first.py), [portable wheel launcher](../../../examples/first_from_wheel.py) and [native launcher](../../../examples/native_from_wheel.py). Both wheel paths charge their own fresh archive verification. Native requires a writable temporary directory with permission to load an extension.

## Inspect the evidence

From `benchmarks/accelerator/no-install` in a trusted full source archive, use Python 3.10 or newer. This path needs only the standard library, the adjacent [catalogue](../new-install/) and the three example sources. It regenerates input and answer hashes and checks both records and the exact report bytes. It does not execute a launcher or load a wheel.

```sh
python3 -I -B -S check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --check RESULTS.md
```

## Run the application

For the five-way study use regular arm64 macOS CPython 3.13 and 3.15. Start with the three exact [0.21.0 release wheels](https://github.com/hugolikesC/speedups/releases/tag/v0.21.0) in a trusted, unchanged directory. The native loader requires the original filename. Use regular files and keep the sources unchanged. Nothing needs to be installed. Replace the first path below.

```sh
w=/absolute/path/to/local/wheels
pure="$w/speedups_lab-0.21.0-py3-none-any.whl"
w313="$w/speedups_lab-0.21.0-cp313-cp313-macosx_11_0_arm64.whl"
w315="$w/speedups_lab-0.21.0-cp315-cp315-macosx_11_0_arm64.whl"

python3.13 -I -B -S driver.py --replay py313.json --pure "$pure" --wheel "$w313"
python3.15 -I -B -S driver.py --replay py315.json --pure "$pure" --wheel "$w315"
```

Replay runs the complete registered order without collecting study timings. For a quick functional check, replace `--replay py313.json` or `--replay py315.json` with `--smoke`. This checks only the two small shapes, using a new process per answer.

To collect independent evidence, keep the machine quiet. Use fresh output paths and run each build separately. No prior replay or smoke is required.

```sh
python3.13 -I -B -S driver.py --measure --pure "$pure" --wheel "$w313" --out trial313.json
python3.15 -I -B -S driver.py --measure --pure "$pure" --wheel "$w315" --out trial315.json
python3 -I -B -S driver.py --verify trial313.json trial315.json
python3 -I -B -S tables.py trial313.json trial315.json --out trial.md
```

Registration was created with `python3 -I -B -S driver.py --freeze "$pure" "$w313" "$w315"`. This command only creates a new `sources.json`. The published lock already contains all three wheel identities, script digests, input and answer digests, method orders and study file hashes. Verification checks internal consistency. Trust the source and evidence provenance separately.
