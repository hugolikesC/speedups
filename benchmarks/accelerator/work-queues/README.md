# Active workers and useful throughput

[Short report](SUMMARY.md) · [Every measured run](RESULTS.md) · [Design and changes](PLAN.md)

For a group that mixes single batches with queued reviews, the follow-up favored **24 active workers**. At that count the slower of the two relative rates was 95.1% of its workload’s best, against 84.8% with 20. For a list of independent jobs that can be refilled immediately, **20 workers** gave the best combined throughput on both queue sizes. Each count excludes the coordinator. On the 40-job queues the difference was small, and each count won one pass. The original, stricter memory rule favored 12 for the index task.

### What changes if the workers are ready?

The [time breakdown](RESULTS.md#how-much-time-went-into-setup) separates preparation from everything after it. Over two queues of 40 reviews, preparing 20 workers saved 5.90 seconds. The 24 workers made up 0.68 seconds after setup. That left a 5.22 second advantage for 20 from a fresh start. The shorter queues also favored 20 after setup. Keep the entire wait in the decision for a fresh group. If workers are already available, the small difference in the second comparison gives little reason to resize the group midway.

## A practical rule

1. Count the tasks that can proceed independently. A list of roles does not tell you how much work can run in parallel.
2. Measure completed, acceptable results from before setup to the last response. Keep timeouts, rejected answers, overlap, memory warnings and slow completions. Check correctness independently.
3. Try a few counts in both orders. For a queue, assign the next independent task to a free worker. For work with shared state, separate the writers and let one person integrate.
4. If lowering concurrency costs little throughput, use the smaller group. Recheck on different tasks and when the service changes. Reserve the machine for a timing trial when collecting local performance results.

These findings apply to short, independent editing assignments in existing conversations. An experiment on long code changes, a different service, or simultaneous writes would need its own controls. None of the scores establishes a cost per job. The machine-wide swap counter includes unrelated local activity. There was no attempt to infer a provider limit from slow responses.

## Audit the observations offline

Run in this directory with Python 3.10 or later. No network access, account, model or compiler is needed.

```sh
python3 -IBS audit.py verify
python3 -IBS audit.py report
```

[observations.json](observations.json) contains only relative timings and counters. Each record gives the phase, run number, active worker cap, total elapsed and preparation times in microseconds, maximum sampled memory pressure level, additional swap-out in KiB and a list of jobs in dispatch order. Level 1 denotes normal pressure and 2 a warning.

Each job is an array of five numbers or nulls. The first three give microseconds from the start of that run to local dispatch, the start event and the completion event. The fourth is 1 for a passing response or 0 for a mechanical failure. The last field gives the interval in microseconds since the previous response on the same worker. It is null for that worker’s first job. Rounding can produce one microsecond of disagreement between independently rounded intervals.

The [audit](audit.py) checks the run design, chronology, reuse of completed slots, overlap, first-dispatch count, totals and decisions. The [checksum](observations.sha256) detects changes to the published sample. The records cannot reproduce service conditions, prove clock accuracy, or grade editorial judgment. Prompts, replies, conversation identities, account details and wall-clock timestamps are excluded. The resulting questions can be read in the fourth Galaxy edition.
