# Does deferring the scanner help the complete session?

This follow-up uses two familiar histories from the [engine comparison](../engine/PLAN.md).
The generated transfer supplies eight snapshots of 32 changed 4 MiB blobs
each. The second input is the same sequence of sixteen speedups revisions.
Use both CPython 3.13 and 3.15 on the same host. The job is always `lines`.

## Design

Compare four fresh processes per round in the prior counterbalanced design.

* `memory` trusts Git's object IDs and loads the changed blobs.
* `chunks` verifies each received object and uses built-in byte counts.
* `default` loads the default compiled scanner once at worker startup.
* `lazy` defers importing and loading that same scanner until qualifying
  blob bytes first reach 16 MiB, including the current header.

The last two keep the verified chunk reader's 64 KiB buffer and use native
counting for reads of at least 8 KiB once loaded. The compiler helper
builds and records both default and portable variants as before. Only the
default library is passed to timed workers. Compilation and the helper's
own load checks are separate from the workers' startup costs.

Use one excluded warmup round followed by eight measured rounds. The
existing schedule places each method twice in every position and every
directed adjacent pair twice. Use the median of total session nanoseconds
as the primary comparison for each history and interpreter. Report lazy
against the built-in and eager verified workers and show the memory
baseline, including any losses. The clock covers process startup, each
one-at-a-time request and complete reply, and final shutdown. The controller
waits for a full line before sending the next ID. Every output byte and
work counter must agree with the existing controls. File caches are warm.
These cases test integration costs on known histories.

## Predicting activation

Before timing, enumerate each complete tree with Git's long raw-path
listing. Deduplicate regular Python blobs by ID, subtract the immediately
preceding snapshot's IDs, and store sorted sizes of the remaining blobs.
Check paths, number of new blobs and payload bytes against the pinned work
counts. For each request, sum sizes of at least 8,192 bytes. The first
cumulative total of at least 16,777,216 predicts activation at that
one-based request. Null means the worker should never load the scanner.
The order of blobs within a request cannot change this index. The worker
receives no future sizes, decisions or commit IDs.

The saved case records `eligibility.changed_sizes`, `by_request`,
`eligible_bytes` and `first_request`. Offline verification recomputes
the threshold from those sizes, checks the prior work, reply digests,
round orders, clocks, build metadata, source pins and record digest.
Reconstructing each individual size from Git requires the input repositories.
The activation request is a prediction from metadata, without extra
instrumentation in timed workers.

## Reproduction

Run from the repository root. Use a full local checkout containing the
pinned commits and set `transfer` to the generated bare repository itself,
created with [inputs.py](../../inputs.py). Use the [scanner build prerequisites](../README.md).
Choose a fresh output file for each interpreter.

```sh
script=labs/history/live/next/scan/lazy/measure.py
python3 -B "$script" --transfer "$transfer" --local . --out NEW.json
python3 -B "$script" --verify NEW.json
```

The verification command needs the published sources, manifests and prior
records. It does not compile a library, open Git objects or time a worker.
