# Paired upgrade test for ordered reductions

This is a follow-up to the [original comparison](../PLAN.md). The developers
have seen the seven designs and their earlier results. Fix two fresh seeds,
2037883 and 3961121, for every design. All 14 streams count. The change in
seeds tests other instances of familiar generators. This study cannot
establish transfer to unfamiliar applications.

## Decision before measurement

Treat the checked Python replacement and the optional checked native backend
as two separate proposed upgrades. For each backend require **all three**
thresholds against the original package within every combination of input
format and interpreter.

* The geometric mean of the 14 complete-stream speed ratios must reach 1.20×.
* The ratio of the sums of the original and candidate stream medians must
  reach 1.20×.
* The worst individual speed ratio must reach 0.80×.

Each ratio is the original time divided by the candidate time. Compute
twice each median using the fifth and sixth sorted scored times. Test the
geometric mean with the product of five times each original value against
the product of six times each candidate value. Use integer arithmetic for
the sum, floor and win tests as well. Rounding affects display only. Report
both decisions even if neither backend qualifies. There is no selecting a
different method on each application. An upgrade can still lose to simpler
controls. Report those losses too. Setup through the first answer is a
diagnostic and has no adoption threshold.

## Matched inputs

The [original generator](../scenarios.py) creates invoices, JSON receipts,
a balance ledger, robot commands, a rolling failure monitor, an ordered
manifest and dense replacements of peak readings. The two input formats
deliver exactly the same ordered sequence of answers.

| Format | Original controls | Original path | Checked Python | Checked native |
|---|---|---|---|---|
| Full immutable tuples | Full, MemoFull | Snapshots | PythonSnapshots | NativeSnapshots |
| Initial tuple and offset edits | Blocks, Specialist | Edits | PythonEdits | NativeEdits |

The original six arms run through the unmodified [parent driver](../trial.py)
and [controls](../controls.py). Full recomputes from scratch. MemoFull caches
projections and reduces all items. Blocks caches short block summaries.
Specialist uses a different task-specific editor in each application.
Use both references and identify the faster one per stream and metric in
hindsight. Always compare within one format. Discovery and conversion of
input formats are outside the study.

The new arms use the [candidate](candidate/README.md) with the same
configuration as the original, including capacity 4,096, automatic reuse,
checked values and verification disabled within the stream. The Python
arm constructs the copied accelerator directly. The native arm uses a
thin subclass of the same accelerator to supply the loaded module to
the new constructor. This integration is experimental. One fresh C11
build for the running interpreter is loaded before the trials. Imports,
compilation, loading and input generation are excluded. This models an
already loaded library.

## Execution and evidence

Use one quiet host, ordinary GIL CPython 3.13 and 3.15, one process at a
time, automatic garbage collection enabled and `PYTHONHASHSEED=280173`.
Freeze the exact parent and candidate sources and publish `sources.json`
before either timed run. Reuse the same prepared immutable input objects
across methods for one stream. The order of streams follows the digest
of each application and seed.

For each stream run one excluded warm pass and ten scored passes. Relabel
the ten methods by their digest with the stream key. Use the rotations
of offsets 0, 1, −1, 2, −2, 3, −3, 4, −4, 5 modulo ten. Order the rotations
by digest for that stream. Each method visits each position once. Every
ordered pair of distinct neighbors occurs once within scored rows.

Select the dispatcher and input before timing. Collect generation zero
before each call. Measure from just before generator creation, including
all per-stream construction, to release after retaining every answer.
Record a second duration from the same start through the first retained
answer. Keep all replies alive at the stop. Use `perf_counter_ns` with
no overhead subtraction. Record the warm pass at index zero followed by
ten pairs of total and first-answer nanoseconds per method.

Reconstruct each history independently by list slice assignment. Verify
every answer and exact type against the parent oracle after each complete
call. Compute counts outside the clock. Check new counters against actual
wrapped project and merge calls and require identical counts on the new
Python and native paths. A failed correctness or source check prevents
record creation. No slow stream is dropped.

The source lock commits to input and answer digests, schedules and work
counts. The timing record also contains the hash of the loaded binary.
Rebuilds can have different binary hashes. Offline verification checks
record integrity, the locked source and data commitments, schedule and
clock fields. Replay repeats the untimed computations with a fresh build.
These checks detect drift. They cannot certify timing accuracy, single-host
provenance or the cause of a speed difference.
