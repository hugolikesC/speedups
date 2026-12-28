# When a whole lookup table pays off

This experiment compares an ordinary per-item loop, a lazy dictionary, the checked finite-domain API and a task-specific solution. It charges construction and every answer, including stable top positions and deletions. Fresh one-frame jobs expose setup costs. The full [plan](PLAN.md) specifies the workloads, lock and decisions.

Run the commands from `benchmarks/accelerator/domains`. No installation, compiler, checkout change or network is required. Use only a trusted copy of this study and its pinned program code.

## Published results

[Full breakdown](RESULTS.md) · [CPython 3.13](py313.json) · [CPython 3.15](py315.json)

Across the 14 full byte jobs the ratio of summed median times for Direct to Domain was 24.79× and 24.11×. Choosing the faster of Direct and Memo per job reduced those ratios to 3.34× and 3.60×. That control beat Domain in four byte jobs on each build. Tailored beat Domain in all 14.

The eight tuple lookups and six rankings changed the overall result. Across all 28 complete streams, the faster general control took about 38% and 40% as long as Domain. On a changing sparse domain, computing unused values can dominate. Review the separate first-frame costs before choosing a method for a short job. Both full recordings passed the untimed replay. These figures describe one shared macOS arm64 system.

## Check and read a published comparison

```sh
python3 -I -B -S trial.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --out local-report.md
```

These two commands need only the standard library, study files, lock and recordings. They regenerate inputs and reference answers, check digests, coverage, schedules, timing structure and cross-build callback evidence. The report shows every median, including losses. A ratio above one favors Domain. General takes the faster of Direct and Memo. Best also includes Tailored. Both assume hindsight for each job.

## Run the code without measuring

By default the following commands read commit `940c2f9eafeca5cba0f15d1fde9f8440626867d4` with local `git archive`. They verify the exact package source hashes, load a temporary isolated package and leave the checkout unchanged.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S trial.py --check
python3.13 -I -B -S trial.py --replay py313.json
python3.15 -I -B -S trial.py --replay py315.json
```

The first command includes edge cases, all keys in every domain, repeated ranks, empty requests, complete deletions, fake clocks and deliberately corrupted records. The second checks the 54 registered jobs and verifies the package's callback counts. Replay additionally matches each unclocked pass to the saved per-frame work. This verifies reproducible behavior. It cannot authenticate elapsed times.

If your copy has no Git history, supply `--source /path/to/pinned/speedups` to `check.py` or to `trial.py` with `--check`, `--replay` or `--measure`. Point to the directory containing `accelerator.py` and the other Python files at that exact revision. A later release will fail the hash check. The scripts never download missing history.

## Reproduce the timings

Use a quiet machine with regular GIL-enabled CPython 3.13 and 3.15. Run the builds sequentially in a clean environment. Measurement omits `-I` so the fixed hash seed can take effect. Keep the original records and use unused paths.

```sh
PYTHONHASHSEED=473195 python3.13 -B -S trial.py --measure --out local313.json
PYTHONHASHSEED=473195 python3.15 -B -S trial.py --measure --out local315.json
python3 -I -B -S trial.py --verify local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out local-results.md
```

Only the study owner needs `python3 -I -B -S trial.py --freeze` once before collecting data. It requires the pinned commit in the local repository and creates `sources.json` without overwriting an existing lock. Keep the published lock for replication.
