# SnapshotReducer comparison plan

Compare one frozen package implementation with Whole, Positional and V on the same complete byte streams. The new policy uses no workload settings, edit offsets, callback inspection, timings or future snapshots. Freeze the package, driver and original source identities before opening fresh applications.

## Adapter

With the repository importable and the original `benchmarks/revisions/trial.py` loaded as `trial`, use its existing factory protocol.

```python
from speedups.revisions import SnapshotReducer

def factories(trial):
    refs = trial.general()
    return {"Whole": refs["Whole"], "Positional": refs["Positional"],
            "V": refs["V"], "SnapshotReducer": SnapshotReducer}

def existing(trial):
    for stage in ("development", "test"):
        for key, sample, _ in trial.streams(stage):
            yield f"{stage}/{key}", sample
```

Each sample is `(scan, merge, documents)`. Use `trial.run` for correctness, `trial.timed` for the full duration and time to first answer, `trial.compare` for strict nested replies and `trial.observed` separately for scan calls, bytes passed to scan and merge counts. The original eight-method scheduler assumes a different panel. Use a new four-method schedule.

## Evidence

1. Report the original 12 development streams and 22 transfer streams separately as **known inputs**. The public results informed the design. Remeasure all four methods together. The previously published V ratios do not apply to this implementation.
2. Have an independent author supply at least three fresh applications with the same contract, each exercised at two unseen seeds. Include a cheap native scan with wholesale replacements, a moving interior region under edits at both ends and an expensive order-dependent reduction. Include phase changes, identical saves and an adverse input whose probe bytes stay stable while the rest changes. Freeze the new generator identities before measuring. Keep this group separate.
3. Check every answer against an independent application reference and Whole. Require exact scalar types, all positions and retained answer stability after release. Check the input digest before and after each run. Separately verify the package work limits per snapshot. Record all failures and omit any invalid comparison from ranking.

## Cost and reporting

Use regular GIL CPython 3.13 and 3.15 on one machine with `PYTHONHASHSEED=280173`. Each stream gets an unscored pass then two independently relabeled Williams squares. In each square take the four cyclic label shifts of `0 1 3 2` and shuffle row order. Seed a local PRNG from the SHA-256 of the stream label. Every method appears twice per position and twice before each other method in scored rows.

Time construction, discovery, all scans and merges, ordered outputs and engine release with saved replies alive. Time to first answer includes construction. Exclude imports, input generation, reference checks and work counting. Keep raw nanoseconds and identities. For each group and interpreter report paired geometric means of reference median over package median, sums of stream medians, wins, ties, losses and extremes. Report first-answer costs separately. Show cheap scans, complete replacements and the misleading-probe case individually. The primary tradeoff is retaining gains on related inputs while containing regressions versus Whole. Do not select a different policy after seeing results.
