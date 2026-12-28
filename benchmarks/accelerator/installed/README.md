# First job from the installed native wheel

See [the results](RESULTS.md) for both timing boundaries, all measured sizes and the separate cost of a local build. The [study plan](PLAN.md) defines the primary comparison and all controls. The [registration](sources.json) binds each worker and analysis script, the complete Python and C package, both release wheels, their extensions, all generated jobs and expected replies, and the execution order.

The application finishes with its full return value in memory. A one-byte signal tells the parent to stop its launch clock. Each worker waits for acknowledgment before it validates the result and emits diagnostics. Neither clock includes transfer of the result to a different process. Applications that send large responses over a network have additional costs.

## Check recorded measurements offline

Run from this directory with CPython 3.10 or newer. These commands need only the standard library, the registered files and the raw records. No wheel, compiler, Git history or network is required.

```sh
python3 -I -B -S check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --out regenerated.md
```

`check.py` checks schedule balance, exact median and crossing arithmetic, table coverage and detection of corrupted records using in-memory examples. `--verify` checks the canonical JSON envelopes, script digests, package and wheel identifiers, generated input and reply digests, every recorded order, module set and clock relationship. Verification cannot prove that a physical time was measured faithfully. Independent recording addresses that question.

## Replay the installed code

Execution requires a regular GIL-enabled, non-debug arm64 CPython 3.13 or 3.15 installation on Apple Silicon, a matching trusted local wheel, `uv` on the command search path, Python development headers and Apple's command-line build tools. The local build comparison invokes the compiler via the installed package. Verify the release checksums before executing wheels. The local wheel inspector checks names, contents, tags and RECORD entries. It does not authenticate a publisher.

Set `W313` and `W315` to the corresponding native wheel paths. Each command creates a new isolated environment, installs offline without dependencies, checks the installed bytes and precompiles the Python modules with timestamp invalidation. The commands leave the original checkout and installed packages alone.

```sh
python3.13 -I -B -S driver.py --check --wheel "$W313"
python3.15 -I -B -S driver.py --check --wheel "$W315"
python3.13 -I -B -S driver.py --replay py313.json --wheel "$W313"
python3.15 -I -B -S driver.py --replay py315.json --wheel "$W315"
```

`--check` uses a separate synthetic seed and serves 106 fresh replies per interpreter. `--replay` first verifies one matching record and then repeats all 840 replies in their original order. Both commands disable the study clocks. Local compilation runs anew. The wheel hash must match exactly. Each local artifact has its own recorded size and digest, since a new build can vary across machines. Replay checks the reconstructed job and answer for each arm, independent of those local binary bytes.

## Record independent measurements

Use a quiet machine. Run the interpreters sequentially. Use new file names for every output. This example keeps the registered wheels and experiment unchanged.

```sh
python3.13 -I -B -S driver.py --measure --wheel "$W313" --out new313.json
python3.15 -I -B -S driver.py --measure --wheel "$W315" --out new315.json
python3 -I -B -S driver.py --verify new313.json new315.json
python3 -I -B -S tables.py new313.json new315.json --out new.md
```

The worker starts with `-s -S -B -X utf8`, the new environment's site-packages directory added explicitly, and `PYTHONHASHSEED=762931`. The parent uses an empty temporary working directory for the install, then stages the worker and synthetic input files there before measurement. It never launches through a shell. The child reads and decodes the full input before the inner clock. The binary wheel is already installed for D and C, but neither direct implementation imports the package. Do not interpret the launch numbers as the cost of a first installation, a physical cold boot or the launch of a general application with unrelated site hooks.

The `read`, `imports`, `build`, `bind` and `run` columns in raw observations are integer nanoseconds. `total` is the sum of the final four. `process` includes `read` and `total` plus launch, common preparation and signaling overhead. Lazy extension loading in the label path contributes to `run`. The shipping path charges bundled loading to `bind`. `L` includes the builder import, compilation, local binding and execution. Comparing L and N only measures the first use after installation. A persistent local build may serve many later processes.

## Recreate the registration

Use a separate clean directory containing `PLAN.md` and all six Python files, without a `sources.json` file. Use the package at revision `fe699a852e7959e249ee64af9e7ae0b2e352976e`. Set `PACKAGE` to that revision's `speedups` directory. To recreate the published registration use the exact two wheel files in CPython version order.

```sh
python3 -I -B -S driver.py --freeze "$W313" "$W315" --package "$PACKAGE"
```

`--freeze` verifies the fixed Python and C source digest, then records the two complete wheel and native extension digests. A locally rebuilt binary can have different bytes. Such a build requires a new registration and new records. Preserve the distinction when comparing runs. The executable sources do not require access to Git or an online package registry.
