# Does a first job repay a local installation?

The [registered plan](PLAN.md) compares an ordinary direct application in an empty virtual environment with four applications that each get their own fresh native wheel install. The two new methods receive distinct catalogue lines and may reuse work after extracting the labels. The two installed controls calculate directly or use a new dictionary of labels. Each environment runs the same job once more in another interpreter.

A first run in a fresh virtual environment may still benefit from earlier execution of the binary, shared Python and installer code, the operating system's file caches and prior signing checks. This experiment cannot guarantee a machine has never executed the binary. It assumes the caller has the wheel locally, already trusts it and needs an in-memory answer. It excludes download time, building the binary and transferring the full answer between processes.

## Recalculate the results offline

Run in this directory with Python 3.10 or newer. These commands need only the standard library and the registered study files and records. They do not create virtual environments, install packages, load Speedups or invoke a compiler.

```sh
python3 -I -B -S check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --check RESULTS.md
```

The synthetic checks cover input generation, the direct and dictionary answers, balanced orders, the ready-byte handshake, setup sequence, arm identity, timing arithmetic and rejected corruptions. The verifier checks source hashes, regenerates all jobs and answer identities and checks each recorded observation. The tables command can write a fresh report using `--out NEW.md`. Checks establish internal consistency. They cannot prove how a physical duration was obtained.

## Record a new pair

Use regular, non-debug GIL CPython 3.13 and 3.15 on one quiet arm64 Mac. Each interpreter must include `venv` and `ensurepip` with its bundled pip wheel. Set `W313` and `W315` to the respective trusted local native wheel paths for Speedups 0.21.0. The [registry](sources.json) contains the release filenames, exact wheel and extension hashes, package source hashes and revision. The driver rejects any mismatch. No repository history, internet access, build tools or separately installed Python libraries are needed.

```sh
python3.13 -I -B -S driver.py --measure --wheel "$W313" --out new313.json
python3.15 -I -B -S driver.py --measure --wheel "$W315" --out new315.json
python3 -I -B -S driver.py --verify new313.json new315.json
python3 -I -B -S tables.py new313.json new315.json --out new.md
```

Run the commands sequentially. Each recording creates 100 temporary environments one at a time, bootstraps pip and installs the wheel in 80 of them, then collects 200 first and second replies. It reports progress after each paired block. Setup failures, missing compiled bytecode, child failures or mismatched answers invalidate the recording. The driver writes a new file only after a complete successful run. It never modifies the invoking environment.

To replay functionality without collecting times, replace `--measure --out NEW` with `--replay RECORD` and keep the matching `--wheel`. Replay repeats all environments, offline installs and first and second replies. Use `--verify` for an inexpensive, installation-free archive check.

## What the times include

The driver checks the wheel before the panel. This reads the archive and can warm filesystem caches. Each installed arm then uses `venv --without-pip`, a separate `ensurepip --default-pip` command and a pip subprocess with no dependencies, package index or pip cache. The wheel install includes compiling Python bytecode. No code probe or inspection of the newly installed files precedes the first application process. Installed Python, C and extension files are checked after both processes finish.

The parent receives two signals from the application. The first marks entry into the worker script. It includes interpreter and virtual environment startup, script parsing, initial imports, pipe overhead and scheduling. A second signal marks completion of the entire tuple. The child keeps the tuple live and waits for acknowledgment before checking it. The reply digest covers all ordered values. The parent compares it with an independently generated expected digest. Each node in the JSON record contains integer nanoseconds.

- `venv`, `bootstrap` and `install` are separate subprocess durations through exit. Bare pays only `venv`.
- `first.launch` and `second.launch` include startup, common imports, input reading and the complete method. The nested `startup` signal and `inner` computation must not be charged again.
- `read` covers reading and decoding the input. `inner` is `imports + compute`. An extension imported lazily inside the public call contributes to `compute`.
- The primary comparison adds `install + first.launch` within each installed observation and compares it with `Bare.first.launch`. The separate all-in comparison includes environment creation and, where applicable, pip bootstrap. The two phases are measured in the same environment on the same file and may share filesystem state.

## Register the original study or a replication

Use a separate directory containing the plan and all six Python files with no existing `sources.json`. Set `REVISION` to the full 40-character source commit and `PACKAGE` to the corresponding `speedups` directory. Use the exact local wheel files in interpreter order.

```sh
python3.13 -I -B -S driver.py --freeze "$W313" "$W315" --package "$PACKAGE" --revision "$REVISION"
```

The driver verifies that both wheels contain the supplied Python and C sources. It records the supplied revision as an operator-provided label. To reproduce the published registration, compare the resulting file byte for byte with the archived one. Rebuilt binaries require a separate registration and new recordings.
