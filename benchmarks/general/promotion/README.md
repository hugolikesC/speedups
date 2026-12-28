# When should an ordered search start indexing?

A directory lookup can reuse partial scans even when no request repeats. This study tests CE's second-visit rule against first-visit promotion and four other controls under equal entry budgets. The unit of work is a complete ordered answer stream on fresh snapshots. [PLAN.md](PLAN.md) specifies the domains, cases, negative controls, inclusion boundaries and the price-sensitive comparison.

## Run locally

Use regular CPython 3.10+ and the standard library. From this directory, keep the adjacent [frozen source](../ideas/CE/experiment.py) in place. A relocated copy may be supplied with `--subject PATH`. Loading requires its original SHA-256. Run only trusted code.

```sh
python3 -I -B -S trial.py --check
python3.13 -I -B -S trial.py --measure --out py313.json
python3.15 -I -B -S trial.py --measure --out py315.json
python3 -I -B -S trial.py --verify py313.json
python3 -I -B -S trial.py --replay py315.json
python3 -I -B -S tables.py py313.json py315.json > RESULTS.md
```

Choose fresh output paths for local measurements. Existing records are never overwritten by trial.py. With no arguments, tables.py uses py313.json and py315.json beside the script. It expects GIL builds on matching recorded platforms.

* `--check` runs an exhaustive small reference, collision and duplicate tests, order balance checks, full untimed replay, meter cross-checks and negative verifier tests. It exercises the timing loop with a synthetic counter, then renders a synthetic report in memory. Nothing is measured.
* `--measure` runs all six methods in one interpreter with fresh state and checks every complete output. Use a quiet machine and the same launch policy for both versions.
* `--verify` checks the source identities, deterministic inputs, ordered answers, work counts, method schedule and clock-field structure. It does not load CE. Verification cannot establish the provenance of a positive elapsed value.
* `--replay` also runs every method once per condition and checks the CE-family instrumentation without taking timestamps.

## Reading a recording

The JSON header identifies the study, hashed sources, Python environment and clock. For each trial, `input_sha256` hashes compact JSON for the eight ordered input triples. `answers` stores the canonical integer results once. The first row of `order` and `ns` is the warm pass. Each remaining row holds one balanced order and the corresponding times **in that order**. The timing includes table construction and release plus all answers for the eight snapshots, with outputs still live.

Each method's `work` array gives logical visits, dictionary write attempts, probes and maximum live entries per table. Visits include comparisons in native tuple search and build visits for eager. Distinct keys determine resident slots, so duplicates can reduce occupancy. No byte footprint or latency is inferred from counts. Results on these two seeds and paired caps cannot establish a general speedup.
