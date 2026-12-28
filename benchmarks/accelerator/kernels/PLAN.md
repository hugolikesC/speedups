# Two-stage stream kernel comparison

## Registration and scope

This is a screen for implementation ideas inside a batch loop. The question is whether one general online rule handles changed fields, repeated keys and ranking better than competitive fixed alternatives. The public application interface, production validation and native code lie outside this experiment.

Before admission, lock this plan, both generators, checks, drivers and each submitted `entries/CODE/kernel.py` by SHA-256. The 99 permanent slots run A through CU in spreadsheet order. A missing file stays missing. Record any known review exclusions with a public reason at freeze, including for unsafe or nonconforming code. Use only trusted reviewed sources. Never import an excluded entry. Later defects stay visible. Any repaired entry needs a separate experiment and a new manifest.

Register admission once on regular CPython 3.13. Every kernel must import and pass all development outputs and separate probes. Repeat the probes plus a complete correctness sweep before scoring each admitted entry on each build. Record exceptions, failed checks and skipped entries explicitly. Discard the entire failed entry's timings on that build. Abort on broken controls or invalid evidence. Rank only entries complete on both builds and show every exclusion, including a failure on just one build. If no candidate qualifies there is no shortlist.

## Matched online work

One factory `make(score, post, initial, k, capacity)` serves one ordered history. Plain input has `initial=None`, watched input a fixed dictionary of existing fields to copy. For each frame apply the absolute replacements to the private fields and return a plain tuple. Score each item with optional `read(name)` and transform by `post`. Inputs and answers are arbitrary plain integers. The map output follows input order with duplicates. Top mode returns the first k **positions** by decreasing final score, resolving ties by increasing position. k stays fixed per instance and varies across jobs. Full maps can be empty. Callbacks are deterministic, pure, total, and cannot keep `read`. No future access, global caches, code inspection or instrumentation in timed kernels.

Capacity C allows C distinct source keys and separately C distinct post inputs between frames. Any retained ordered frame has at most C positions. C=0 allows only field state across calls. Within-frame temporary work may be larger. The probes exercise empty watched dictionaries, no-ops, changes during empty frames, negative and very large integers, permutations, conditional and repeated reads, all ties and varying frame lengths. One finite witness uses 17 distinct keys with 17 distinct raw scores and full output, permuted across frames. With C=0, 1 and 4 at most C source evaluations and 2C post evaluations can be omitted on a new frame. A final value may already travel with its source key, which explains the second C allowance. Call logging runs only in this probe. Passing is necessary evidence under the opaque callback contract. Finite probes cannot certify memory use, lack of cheating, or arbitrary future behavior.

A separate oracle recomputes every position in order, fully sorts pairs keyed by (negative score, position) and retains complete expected replies. Check every map value and ranked index, tuple and integer types and unchanged dictionaries after each run. Digest ordered input frames and full expected outputs. Timing validation and replay include warm-ups and every measured pass.

The three methods in each local block are

* **Direct** evaluates every position using nested built-in maps and a bound field lookup.
* **Bounded** uses separate capped final-value and post LRUs. On plain frames above capacity it groups duplicate inputs temporarily. Watched frames group keys, validate touched fields lazily after any real edit and refresh the read set after a miss. Equal read values guarantee the same branches by determinism, even when dependencies can change. At capacity zero it can still group within a frame.
* **Candidate** uses the submitted independent kernel exactly as frozen.

Both controls select top positions by a bounded heap for small k and stable sort at k ≥ one quarter of the frame. Each candidate gets its own matched controls to localize drift and isolate failures.

## Workload commitments

Development uses seed 1967324, eight frames of changing widths and 880 positions per stream. Cross four modes with three profiles, 12 streams in all. The applications compute parcel charges, conditional store discounts, listing relevance and replenishment priority. Repeat samples a small working set under sparse field updates. Rotation brings disjoint keys and broad updates. Eviction cycles a working set above capacity. Caps range from 0 through 256. Include cheap transformations, rank ties, no-op writes and changed control fields.

After selection, generate **separate** confirmation inputs. Change the four callback pairs to trip duration, transfer arrival, fulfillment margin and dispatch urgency, with source ranges outside development. Each seed supplies 20 streams across these modes and five profiles.

| Profile | Pressure |
|---|---|
| tiny | Four short frames with little room to recover setup |
| burst | Reuse, unseen batches with changing state, then reuse from a new pool |
| overflow | Cyclic keys above caps 0, 1, 24 and 47, repeated inside a frame |
| moving | Overlapping windows of changing length with duplicates and sparse edits |
| volatile | Disjoint batches with broad field changes in watched programs |

These are disjoint generated cases with public design and callbacks. The jobs loosely model business operations. They have no sample-based claim about the frequency of any profile in deployed software.

## Timing

Use the same arm64 macOS host and regular GIL CPython 3.13 and 3.15, hash seed 280173, ordinary garbage collection and no optimization flags. Run one process at a time. Development may be split into contiguous groups, with one identical partition on both builds. Within each group use spreadsheet order. Confirmation uses the frozen shortlist order in a single process per build.

For each entry and job, run one warm-up triplet then each of the six permutations of Direct, Bounded and candidate once, ordered by fixed digests of entry and job. Each method occupies each position twice and follows each other method equally often within measured triplets. Rebuild the instance each pass. Prepare equivalent caller inputs outside the timer, including new dictionaries and item tuples, with a young-generation collection before the timer. Imports, data generation, copying the caller's inputs, oracle work and verification sit outside. Measure wall nanoseconds with `perf_counter_ns` from factory invocation through all calls, storage of every answer and synchronous release of the bound method and engine. First response ends after storing answer one and includes setup. Keep all replies alive through the stop. Deferred cycle collection may fall outside this boundary. No solver counters or clocks inside callbacks. No outlier deletion or subtraction of timer costs.

## Fixed decision and caveats

Drop only the initial warm-up for analysis. For each stream, build and method compute twice the median as the sum of the two middle measured readings. Define R as the smaller control median divided by the candidate median. This per-stream reference is deliberately difficult to beat and can change from job to job. The operational cost of choosing that control in advance is unspecified. Each R compares identical inputs.

Rank by the lower of the two build-specific products of full R across equally weighted jobs. This gives the same order as the lower geometric mean. Break ties by the highest worst individual R across builds and jobs, then earlier slot. Use exact rational comparisons throughout selection. Select the first two overall and first in each mode in map, watch, map-top, watch-top order. Remove duplicates preserving order, then fill from the overall ranking to six or all qualifiers if fewer. Write an immutable decision including both development record digests. Derive two distinct fresh seeds by hashing this decision with ascending counters starting at zero, reducing modulo 2³¹−10,000,000 and adding 10,000,000. Verify the lock before creating confirmation jobs. The generator design stays frozen throughout.

Report admission, both builds, first and full ratios, exact wins/ties/losses, control totals, all mode and profile summaries for finalists and observed counterexamples. Confirmation ranks use the same rule, descriptively. A small or mixed gain can reflect timing noise, interpreter differences or favorable sampling. Selecting and reporting the strongest of several survivors introduces further selection bias. This study alone cannot establish a general production gain. In particular inspect setup on tiny calls, cold or volatile changes, spill beyond capacity and the largest measured loss before borrowing a strategy.
