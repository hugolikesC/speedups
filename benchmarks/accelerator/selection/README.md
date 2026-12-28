# Can a short calibration pay for itself?

This follow-up compares two fixed implementations and two learned choices on 99 published [recipes](../recipes/README.md). A job contains the complete frame sequence. The ungrouped selector learns one choice per recipe. A second selector also inspects the first and last frames. Its feature calculation is inside the call timer. Both policies train independently before either sees the new test jobs.

The [short report](SUMMARY.md) explains how to estimate payback. The [paired results](RESULTS.md) contain all 99 recipes on both builds. The ungrouped choice cut aggregate time after training by 6.8% on Python 3.13 and 5.3% on 3.15. Including training, even 100 four-job cycles still cost more than running the reference. Estimated pooled break-even came at 258 and 331 cycles. Those counts depend on the mix. More than half the individual recipes had no estimated payback.

Start with the [plan](PLAN.md). The main result compares the total cost of fitting and then serving the first four jobs with the cost of simply running the reference. The steady ratios omit training. A break-even value of 10 means 10 repeats of the same four-job mix, or 40 jobs per recipe. Never means no positive measured saving in that mix.

Run from `benchmarks/accelerator/selection` in a trusted checkout. Python's standard library suffices. The scripts request no network access, install nothing and use new output paths only.

## Read and verify

```sh
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --out local-report.md
```

These commands verify the lock and records without importing the examples or calling Git. They recompute the choice for each training group from the individual calibration durations, check dispatch and schedule coverage and reconstruct the nine constituent chunk digests. The report pairs jobs with matching inputs and answers. Runtime choices may legitimately differ. The job tables include the slower outcomes.

## Run checks and reproduce decisions

Execution uses a temporary package from a local read-only Git archive of commit `449b00615569122d9a5c7a6d6287177b04c6dc4d`. All package and application identities must match the lock. The archive is read without checking out the commit. If the local Git history is unavailable, add `--source DIR` to the source-dependent driver commands. Supply a trusted export of that exact revision with `speedups/` and `benchmarks/accelerator/recipes/` under DIR. For the independent synthetic check use `check.py --package DIR/speedups`.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --check A
PYTHONHASHSEED=280173 python3.13 -B -S driver.py --replay py313.json
PYTHONHASHSEED=280173 python3.15 -B -S driver.py --replay py315.json
```

The synthetic suite exercises the actual selector on tiny fixtures and generated clock values. It tests guard boundaries, different choices across builds, incorrect answers, corrupted records and repeated or missing chunks. The driver's check runs training inputs only, using a simulated clock. Omit the code to inspect every recipe.

Replay regenerates training and test jobs. It supplies the logged inner durations to the pinned selector's clock argument in the exact alternating order. Unmeasured internal overhead is assigned to the end of the simulated interval. Replay checks the decisions, full answers and work identities without relying on a new timing run to reproduce noise. Clock values themselves cannot be authenticated by this procedure.

## Fresh measurement

Use ordinary GIL CPython 3.13 and 3.15 on one quiet machine, sequentially. Set a fixed hash seed in a clean environment without custom module search paths. Keep the published lock. Only initial enrollment needs `python3 -I -B -S driver.py --freeze`.

```sh
set -eu
mkdir local
for tag in 3.13 3.15
do
    py="python$tag"
    for part in 1 2 3 4 5 6 7 8 9
    do
        PYTHONHASHSEED=280173 "$py" -B -S driver.py --measure \
            --batch "$part" --out "local/$tag-$part.json"
    done
    "$py" -I -B -S driver.py --join local/"$tag"-*.json --out "local/$tag.json"
done
python3 -I -B -S driver.py --verify local/3.13.json local/3.15.json
python3 -I -B -S tables.py local/3.13.json local/3.15.json --out local/RESULTS.md
```

Each recording stores one row per recipe. The four training samples and four test jobs follow seed order, with local before turnover. The first held timing row is the warm-up. Each subsequent duration is indexed by its recorded arm order. Sample generation, total fitting, the portion spent inside the selector and sample release are reported separately. Use the full calibration charge when considering deployment without ready-made examples.
