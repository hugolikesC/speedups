# A matched test of delayed indexing

This study compares an experimental portable integer backend with Eager, the checked release implementation, and two direct controls. See the [fixed decision rule](PLAN.md) for the sample, timing boundaries and rejection conditions. The candidate is [here](_deferred.py). Only its portable factory binding differs from the released wrapper in the candidate arm.

## Local requirements

Run these commands from this directory in a trusted Git checkout with commit `092902708e788fbc608a4e945f7914eee6a18569` available locally. Use `--repo PATH` with each command to point to a different repository containing that commit. Python 3.10+ and a local Git executable are sufficient for protocol tests and replay. No native compiler or package installation is needed.

The driver reads exact paths using `git archive`, with object replacement and lazy fetching disabled. It processes the archive in memory. Each package namespace has an empty search path and is populated from the archived Python bytes. Running this comparison does not change the checkout or import the working copy of the package. Only use code you trust.

## Review the evidence

The self-test uses the actual pinned package, controls and oracle, synthetic application stand-ins and a counter. It exercises all four methods, method order, pressure handling, negative evidence tests and decision boundaries. The offline verifier checks the manifest, enrollment, job coverage, work bounds, schedules and raw timing format. Replay re-executes the input generators, oracle and methods without consulting a clock.

```sh
python3 -I -B -S check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py --check RESULTS.md
PYTHONHASHSEED=280173 python3.13 -B -S driver.py --replay py313.json
PYTHONHASHSEED=280173 python3.15 -B -S driver.py --replay py315.json
```

## New recording

Use a clean copy with the pinned files and access to the local Git history. Leave existing timing files intact elsewhere. Repeating a freeze or admission verifies an existing file. Measurement requires a new output path. Run serially with GIL CPython 3.13 and 3.15 on the same quiet arm64 Mac.

```sh
set -e
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --freeze
python3.13 -B -S driver.py --check
python3.15 -B -S driver.py --check
python3.13 -B -S driver.py --measure --out py313.json
python3.15 -B -S driver.py --measure --out py315.json
python3.13 -B -S driver.py --verify py313.json py315.json
python3.13 -B -S tables.py > RESULTS.md
```

Each JSON file wraps canonical `data` with its SHA-256. The input record in `admission.json` holds complete payload and reference-output digests. A timing entry such as `data.entries.G.jobs["ordinary/16"]` contains five rows of full-stream durations in nanoseconds and a corresponding order for each. Digits 0 through 3 identify Direct, Checked, Eager and Deferred. Drop the first row to reproduce the medians. The separate work record includes callback counts and ordered frame trace digests. The routes array counts direct, reuse and replay frames respectively.

The report labels both positive and negative outcomes under a predefined rule. Repeated low-capacity cases reuse the original inputs. Neither the additional budget checks nor the two builds supply independent application samples.
