# Ordered edits benchmark

The [plan](PLAN.md) compares complete snapshots and explicit splices in
separate groups. The same application and seed give the same answers for
both interfaces. The study includes construction and destruction on every
complete stream. It covers seven generated workloads on one machine.

Run from this directory in a trusted checkout. Python's standard library
is sufficient. The driver imports only the study's `frozen/speedups` copy
of the relevant package modules.

## What the first comparison found

Read the [complete results](RESULTS.md) together with the [3.13 recording](py313.json) and [3.15 recording](py315.json). On both builds the snapshot API won four of fourteen jobs against a full fold and two against the faster snapshot control. With supplied splices the first checked implementation lost all fourteen comparisons to the block editor. Lower projection counts did not compensate for the cost of keeping exact keys, validating summaries and maintaining the tree on this panel.

## Reproduce the checks

~~~sh
python3 -I -B -S -bb -X dev test_trial.py
python3 -I -B -S trial.py --verify py313.json py315.json
python3.13 -I -B -S trial.py --replay py313.json
python3.15 -I -B -S trial.py --replay py315.json
python3 -I -B -S tables.py
~~~

The tests use small generated streams and an artificial clock. Verification
checks the stored records against the source lock. Replay runs the full
calculations again and never measures time.

## Record new times

Keep the published `sources.json`. Use unused output names and run the
interpreters separately on an otherwise quiet host.

~~~sh
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --measure --out local-313.json
python3.15 -B -S trial.py --measure --out local-315.json
python3 -I -B -S trial.py --verify local-313.json local-315.json
python3 -I -B -S tables.py local-313.json local-315.json > local-results.md
~~~

Only the original study setup uses `python3.13 -I -B -S trial.py --freeze`.
It requires a fresh directory without `sources.json` and verifies that the
frozen copies of `__init__.py`, `accelerator.py` and `_edited.py` equal
those in the checkout's `speedups` package. Publish that lock before any
measurements. Run `trial.py --check` on both runtimes to check the full
streams against the lock without timing. The original filenames are
`py313.json` and `py315.json`. Use `tables.py > RESULTS.md` to render them.
