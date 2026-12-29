# Two stages on the first call

This challenge asks whether a portable strategy can beat a fresh `functools.cache` under a specific contract. A batch contains one exact primitive type of raw value. All prepared keys also share one type. Both callbacks are pure and total on these values. The [registered plan](PLAN.md) defines the four controls, workloads, primary outcome, selection rule and failure handling.

The clock starts after imports, code loading, binding and batch construction. It includes the entire first call, including any local imports and cache setup. The result measures an already loaded application. Process launch and package installation require separate studies.

## Inspect an archive

Run from this folder, keeping the neighboring [stages](../stages/) folder in place. Python 3.10 or later and its standard library suffice for offline verification. No installed speedups package or network is needed. Start by inspecting the study scripts. The commands below check the registration chain and regenerate the tables without executing submitted methods or applications. The test uses generated stand-ins and artificial observations.

```sh
python3 -I -B -S check.py
python3 -I -B -S driver.py --verify probes313.json probes315.json devjobs.json \
  dev313.json dev315.json selection.json confirmjobs.json confirm313.json confirm315.json
python3 -I -B -S tables.py --development --check DEVELOPMENT.md
python3 -I -B -S tables.py --check RESULTS.md
```

Use `tables.py --jobs CODE` to print every paired confirmation observation for a selected entry. Add `--development` to inspect development observations. Job numbers index the corresponding registry starting from zero. Each observation pairs a method in `order` with the value at the same position in `ns`. Failed calls keep their status and any recorded duration. The primary outcome stays tied to the first pick on each interpreter. Read the losses as well as the totals.

Verification checks source fingerprints, canonical records, identities, the admission list, call order, positive durations, failure records, ranking, selection and table arithmetic. It cannot authenticate the machine, elapsed times or human review. Replaying recomputes workloads and answers. A different execution environment can change results.

## Execute trusted submissions

**Review every application and submitted source before execution.** The structural checks are filters. They offer no sandbox. The probes, registration, measurement and replay commands run Python code. Skip these commands if you cannot establish trust. Candidate `check.py` files are fingerprinted but never automatically run.

For a clock-free replay of archived observations, use the matching regular GIL-enabled CPython patch releases on arm64 macOS. Keep the fixed hash seed and interpreter flags. Omit `-I` on these commands so Python reads the seed.

```sh
unset PYTHONPATH PYTHONHOME
export PYTHONHASHSEED=952731
python3.13 -B -S -bb driver.py --replay probes313.json dev313.json confirm313.json
python3.15 -B -S -bb driver.py --replay probes315.json dev315.json confirm315.json
```

## Record a new run

Use a separate working copy with the scripts, plan, `frozen/first.py`, `entries` and adjacent `stages` sources. Keep the existing records and reports outside this fresh folder. Commands create new files and refuse to overwrite results. `--stages DIR` and `--entries DIR` can point at different source locations on every command.

Each slot under `entries` supplies `candidate.py`, `check.py` and `README.md`. The freeze step accepts `--reviews DIR` with one `CODE/REVIEW.json` per reviewed slot, or `--reviews FILE` pointing to an archived `sources.json` with embedded reviews. Seven ASCII strings identify each review. `candidate` and `reviewer` are slot names, `source_sha256` pins the exact candidate, `status` is `pass` or `reject`, `concern` is empty for a pass and required for a rejection, and `reasoning` and `idea` are nonempty. Missing or invalid evidence produces a visible exclusion. If additional operator exclusions apply, supply each as `--reject 'CODE=REASON'` during freezing. When reproducing a source registry, repeat all its operator exclusions explicitly.

Run sequentially on a quiet machine. Supply your own reviewed directory or the earlier source registry in place of `../reviews`. Finish recording development and freeze the ordered picks before confirmation. Stop before confirmation if no entry qualifies.

```sh
set -eu
unset PYTHONPATH PYTHONHOME
export PYTHONHASHSEED=952731
python3.13 -I -B -S driver.py --freeze --entries entries --reviews ../reviews
python3.13 -B -S -bb driver.py --probe --out probes313.json
python3.15 -B -S -bb driver.py --probe --out probes315.json
python3.13 -I -B -S driver.py --register dev
python3.13 -B -S -bb driver.py --measure dev --out dev313.json
python3.15 -B -S -bb driver.py --measure dev --out dev315.json
python3.13 -I -B -S driver.py --select
python3.13 -I -B -S tables.py --development --out DEVELOPMENT.md
python3.13 -I -B -S driver.py --register confirm
python3.13 -B -S -bb driver.py --measure confirm --out confirm313.json
python3.15 -B -S -bb driver.py --measure confirm --out confirm315.json
python3.13 -I -B -S tables.py --out RESULTS.md
```

An isolated selection split limits feedback from measurement. The applications themselves were already public. New seeds, shaped duplication and shuffled batches do not establish a representative distribution of real deployments.
