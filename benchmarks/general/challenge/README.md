# Challenging an optimization with a fourth implementation

Each target pairs `../programs/CODE/trial.py` with `CODE/competitor.py`. The first module supplies `cases(seed)`, `label()`, `direct(payload)`, `strong(payload)` and `optimized(payload)`. The second supplies `competitor(payload)`. The driver labels the last method `rival`. The same target letter is used on both sides. Run trusted sources only.

## Reproduction

Use a regular GIL build of CPython 3.10+ for software checks. Run these commands from this directory. The example uses target AA. Substitute any available target.

```sh
python3 -B check.py
python3 -B driver.py --check AA
```

The first command creates miniature fixtures in a temporary directory and tests cloning, schedule balance, type mismatches, exceptions, missing APIs, invalid records, source changes, ranking and the failure register. It never opens actual submissions and uses a synthetic counter. The second checks the chosen pair on visible seeds 1 and 2.

For a new study, stage all pairs first and run `python3 -B driver.py --freeze` once before any measurements. This writes a new `freeze.json` and includes missing slots explicitly. For a published study, keep its existing freeze. Paths are relative. Any change to the protocol, executable submissions or occupied slots invalidates the freeze.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --measure AA --out AA/py313.json
python3.15 -B -S driver.py --measure AA --out AA/py315.json
python3.13 -B -S driver.py --verify AA/py313.json AA/py315.json
python3.13 -B -S driver.py --replay AA/py313.json
python3.15 -B -S driver.py --replay AA/py315.json
python3 -B driver.py --report > RESULTS.md
```

Run one fresh process per target per interpreter, serially on a quiet machine. Use new output paths. Python must honor the hash seed during measurements, so avoid `-I` and `-E` there. Each record contains the frozen study identity, runtime, application labels, input and output digests, literal sizes, orders and raw nanoseconds. Captured failures are valid records. A successful write prints either an agreement message or explicit `FAILED` lines. Missing sources or process-level failures can prevent a write.

* `--verify` checks source identities, checksums, record structure, schedules, timing cells, failures and the distinction between seed inputs. It executes neither tested method nor generator.
* `--replay` adds an untimed execution and compares the regenerated job identities and every method’s answer. Failed targets replay the complete schedule to reproduce later failures. Use the original interpreter for these checks.
* `--report` reads the conventional paths `CODE/py313.json` and `CODE/py315.json`. Explicit file or directory arguments override these paths. For example, `python3 -B driver.py --report local-recordings` checks all JSON files recursively in that evidence directory. Use one record per target and interpreter. Other JSON files there will be rejected. The report lists missing evidence and failed comparisons, including targets where the rival failed.

See [PLAN.md](PLAN.md) for the interpretation, cost boundary, independent seeds and exact qualification rule.
