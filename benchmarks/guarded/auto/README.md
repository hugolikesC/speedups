# Can a regex compiler find the useful prefix itself?

This experiment gives two compilers the same complete Python expression and flags. Auto can move leading tests behind a mandatory literal. Direct compiles the original spelling. Both return native patterns. The main comparison charges both for compiling and then collecting every match across a stream. The first-document and precompiled comparisons separate startup from scanning.

See [the algorithm](ALGORITHM.md) for supported forms and [the plan](PLAN.md) for assignment, admission, timing and interpretation. A ratio over one favors Auto. Kept fallbacks show the cost of checking whether a pattern qualifies. Even an unchanged expression can show timing variation.

## Quick checks

Run from `benchmarks/guarded/auto` in the source tree. These commands use Python 3.10+ and the standard library. They work without application files, manifests or results.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb test_trial.py
```

The second command builds temporary synthetic applications, uses artificial clock values and checks both report paths, malformed evidence and source drift. It uses a stand-in for the older study. Only run application scripts you trust. They execute arbitrary Python code during generation.

## Check published evidence

With the matching sources, applications and records present, use the existing manifest. Verification checks file identities, checksums, round order, evidence shape and bounds without importing applications. Replay generates the inputs and runs both matchers without timing. It compares all job identities and decisions to the supplied records. If a release changes regex behavior, replay each recording with its own interpreter. Neither check proves how a recorded duration was obtained.

```sh
python3 -I -B -S trial.py --verify py313.json py315.json
python3 -I -B -S trial.py --replay py313.json py315.json
python3 -I -B -S tables.py
```

The report goes to standard output. To compare your own pair pass the 3.13 and 3.15 files in order and optionally add `--out NEW.md`. The paired report requires matching OS and machine architecture and lists any differences in available applications.

## Make fresh recordings

For a **new enrollment only**, run `python3 -I -B -S trial.py --freeze --held-directory DIR` once. It hashes `DIR/CODE/workload.py` without executing those files. Omitting the directory uses `applications/`. Publish `sources.json` before opening the applications, then place the exact files at `applications/CODE/workload.py`. Missing slots remain missing. Keep unchanged code and complete evidence when repeating an existing experiment.

```sh
python3 -I -B -S trial.py --check A
python3 -I -B -S trial.py --check
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --measure --out local313.json
python3.15 -B -S trial.py --measure --out local315.json
python3 -I -B -S trial.py --verify local313.json local315.json
python3 -I -B -S trial.py --replay local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out LOCAL.md
```

Run one measurement at a time using regular GIL builds on the same quiet host. Measurement requires the explicit hash seed and therefore omits `-I`. The runner refuses to overwrite outputs. Each JSON file must be under 3,800,000 bytes. Missing and rejected applications print a status and stay visible in the report. A method failure stops measurement.

## Optional earlier applications

`legacy.py` separately reuses the parent guarded-marker study, including its original manifest, applications, seeds and admission. It reconstructs the ordinary raw regex and checks each reference reply against the earlier loader. Both methods then receive only that expression and flags zero. The earlier protocol does not constrain first documents, so this comparison includes series and ready only. It never uses old timing records. Treat this as a repeat on previously studied inputs.

For a new secondary enrollment, create `legacy-sources.json` once with `python3 -I -B -S legacy.py --freeze`. With that manifest and the parent study present, run the secondary commands independently.

```sh
python3 -I -B -S legacy.py --check
export PYTHONHASHSEED=280173
python3.13 -B -S legacy.py --measure --out local-legacy313.json
python3.15 -B -S legacy.py --measure --out local-legacy315.json
python3 -I -B -S legacy.py --verify local-legacy313.json local-legacy315.json
python3 -I -B -S legacy.py --replay local-legacy313.json local-legacy315.json
python3 -I -B -S legacy.py --report local-legacy313.json local-legacy315.json
```
