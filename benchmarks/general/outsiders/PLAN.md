# Transfer to independent applications

## Question

A program's optimized method has one more test. Does it still save
end-to-end time on inputs designed by someone else for a different use
of its operation? Ordinary traffic is the primary comparison. Keep
adverse traffic in a separate section with the same checks and metrics.
There is no selection round or fallback to a different optimizer.

## Enrollment and seeds

Use the 99 targets in [the original order](../trial.py), A through CU.
Each target has three possible source files.

| Role | File relative to this directory | Functions |
| --- | --- | --- |
| Original program | `../programs/LETTER/trial.py` | direct, strong, optimized |
| Independent challenger | `../challenge/LETTER/competitor.py` | competitor |
| Application | `LETTER/workloads.py` | cases, label, special |

Freeze the driver, evaluator, checks, report code, this plan, the
original trial harness and all available program sources before
evaluation. Freeze reads file bytes only. Each absent file receives a
null pin. It stays absent throughout that enrollment. Do not replace
a missing or incorrect method, drop a slow one or revise the sample
after seeing results. Do not attempt to measure a changed source.
Retain the frozen manifest for replay.

Derive two distinct seeds from the table of the 297 role pins. Serialize
the table with sorted keys, compact separators, ASCII JSON and no final
newline. For counters starting at zero, prepend the ASCII prefix
`outsiders-1/seed/COUNTER/` using decimal COUNTER. Read SHA-256 as
a big-endian unsigned integer. Reduce modulo 9,000,000 and add 1,000,000.
Keep the first two distinct numbers. This fixes the sample at enrollment
without a search over seeds. The inputs remain separate from each
program's original development data.

## Calls, outcomes and failures

`cases(seed)` gives ordinary then adverse payloads. Each application
supplies two ASCII descriptions via `label()`. Use the original literal
domain of nested immutable tuples, plain integers up to 256 bits in
magnitude, ASCII strings, bytes, booleans and None. The maximum depth
is 12. Each input and output has an ASCII literal of at most 1 MiB.

All five methods receive the same logical payload and return a complete
answer. Require pure deterministic methods with no retained warm state.
The application specialist obeys the original program's restrictions
on information available to the algorithm. Its implementation may use
the application's semantics. Its setup belongs inside the call.

Take the direct warmup as the reference. Validate types recursively
and compare complete ASCII literals including tuple order and type
distinctions. Keep every successful answer until the job ends and
check it again. Store lengths and hashes of the input and reference,
plus the digest of any valid literal that disagrees. Hashes alone never
decide equality during a run.

A missing challenger is explicitly reported. An import or function
error affects just the methods depending on it. An invalid case
generator affects both jobs for that seed. An invalid input affects
its own job. A missing or invalid initial reference blocks comparison.
After a method fails, keep its error, first failed call and any prior
successful durations. Skip its remaining slots. Never score a partial
method. A later direct failure invalidates ratios for that job.
Infrastructure errors and irreproducible findings block a verified
record. Report issues separately, including label errors, identical
inputs on the two seeds, and differences between runtimes. Retain the
planned weight of both seeds even when their inputs coincide.

## Measurement

Run ordinary GIL CPython 3.13 and 3.15 separately with garbage collection
enabled and PYTHONHASHSEED=280173. Use the same manifest. Run one
process at a time. Process targets in order, optionally in contiguous
batches. Within each target use both kinds for seed one and then both
kinds for seed two. Do not retry completed batches for a better result.

Number Direct, Strong, Optimized, Rival and Special from zero through
four. Use one excluded warmup in that order. Score ten calls per
method. Start with (0, 1, 4, 2, 3), add each cyclic shift modulo five to
its entries, then include each reversed order. Sort the ten orders by
the SHA-256 of `LETTER/KIND/SEED/DIGITS`. Here DIGITS concatenates
the five method numbers. Each method occurs twice in each position
and each directed adjacent pair occurs twice. Every pair has five
appearances in each relative order. Empty slots preserve that last
property for surviving pairs. Exact position and adjacency balance
require the full field.

Outside the clock, reconstruct each payload recursively for every call,
including fresh tuple, text and byte keys where Python permits. Preserve
aliases within a call. The interpreter can share short singleton values.
Generate no input hashes on the timed copies before use. Collect
generation zero. Time one complete call with perf_counter_ns, including
setup, indexing, processing, materialization and release of temporary
state. Keep the returned answer alive through the stop. Exclude module
loading, generation, input copying, validation and releasing the final
reply. A fresh call does not imply a cold interpreter or processor.

## Analysis

Take each method's median of ten scored durations. Sum the middle two
integer nanosecond readings to represent twice the median exactly.
Divide control by optimized. Values above one favor optimized.

* **Fastest** takes the fastest correct alternative available on that
  job. **All four** restricts the same comparison to jobs where every
  alternative succeeded.
* **Special** uses the independently written application specialist.
* **Base** takes the faster of direct and strong and requires both.
* **Rival** uses the independent challenger.

Fastest and Base have hindsight. Resolve equal control labels in
direct, strong, competitor, special order. Require a valid reference,
optimized run and eligible comparator for each ratio. Count strict
wins, ties and losses before rounding. For each runtime and traffic
kind show eligible jobs, sums of paired medians, geometric mean,
minimum, maximum and targets won on both seeds among those with two
eligible jobs. Show each job, faster methods and every issue.

The traffic patterns are synthetic. The two seeds per application
share code. A small elapsed time can amplify measurement noise in a
ratio. Results describe these jobs and runtimes. They cannot establish
a universal probability of a speedup or certify every input allowed
by an application's contract.
