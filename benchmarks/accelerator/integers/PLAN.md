# Integer programs on previously published applications

## Question and scope

Can one checked integer API improve complete application streams once scoring, postprocessing, changing fields and stable ranking all count? The primary comparison is **Native against Best on ordinary traffic**, with adverse traffic reported separately. Compare portable Python and native code on identical inputs. Keep the previous repeated-win gates unchanged.

The [application classes](../PLAN.md), generators, earlier controls and original recipe were public before this study. The new seeds support a within-class replication. They offer no evidence of blind transfer to unrelated programs. Many applications can share computational structure. A common host, two builds and two seeds per application limit the conclusions to the tested conditions.

## Lock before recording

Use all 99 prior slots A through CU in spreadsheet order, cycling through PLAIN, WATCH and RANK. Keep the original assignments, workload code, input contract, oracle and controls. Verify the previous lock against source bytes. Freeze its digest and application and runtime hashes again, along with this plan, harness, tests, reporter and the complete new source snapshot under `frozen/speedups/`. Use the original three v0.17.0 files under `../frozen/speedups/` for Integrated. Import the two releases under separate package names and verify module locations.

Run the [existing oracle](../oracle.py) on **41864291** and **96127513**, in that order, ordinary then adverse. Generate twice at admission. Require identical inputs, stable descriptors and distinct streams across seeds within each traffic kind. Each input has an initial field tuple and 8 to 48 frames of absolute replacements and ordered integer requests. Keep the previous limits including 1,024 to 24,000 total requests. Store the SHA-256 of each complete ASCII input and response tuple, dimensions, work descriptors and any failure. Require the same registration on both builds. Preserve missing or invalid slots. No substitutes, case-specific recipes, outcome-driven reruns, timing floors or changes to the locked code.

## Methods

| Name | Fixed procedure |
| --- | --- |
| Direct | Compute both stages for every position |
| Frame | Compute once per distinct request in the current frame and expand the result |
| Across | Cache item answers and postprocessing by raw score without a stream-local limit. Use reverse field subscriptions and invalidate changed dependencies |
| Special | Call the original application-specific online solution |
| Integrated | Use v0.17.0 auto with capacity 4,096, `map` or `watch`, `then(post)` and, for RANK, `top(k())` |
| Portable | New Python integer API, auto, 4,096 |
| Native | New native integer API, auto, 4,096 |
| Portable0 | New Python integer API, direct, zero |
| Native0 | New native integer API, direct, zero |
| Forced | New native integer API, reuse, 4,096 |

The [three general controls](../controls.py) assume valid input. Across may retain historical reverse subscriptions until the corresponding field changes. For RANK these controls take the largest values with `heapq.nlargest` over ascending positions. Across may reuse the final order when values are unchanged. Special can exploit domain knowledge. The package methods pay their own input checks with optional independent verification disabled. Auto and Forced may follow identical routes. Their difference can include measurement noise.

Keep only stateless configurations outside each call. For every integer stream construct a new `config.integers(score, post, initial=state, k=k)`. State is None for PLAIN and a fresh dictionary otherwise. Only RANK gets a width. Supply `apply(items, dict(changes))` on every frame, including empty changes. Every position or requested rank appears in the answer. Allow no stream-specific setup in advance and no reuse across streams.

## Checks

Compute the score and postprocessing independently for every position with the old oracle. For RANK fully sort by descending final value then ascending position. Require exact plain tuple and integer types and all frames in order, including earlier replies, after every pass. Check that inputs stay unchanged. Reproduce each registered input, answer and descriptor. A failure discards that application’s partial timings. Preserve its stage, job, method, pass and bounded reason. Report it against the full denominator of 99.

After timing, instrument score and post callbacks separately for Direct, Frame and Across. For each package recipe run an unclocked pass with original callbacks, then one with independent call counters. Verify every reply and the backend of each integer operation. Check each frame’s input count, score evaluations, post calls and strategy. Require reported calls to equal observed calls and the same work on both passes. Save totals, strategy frequencies and a SHA-256 over the ordered frame records. Special can bypass both callbacks, so omit its work count. Never infer elapsed time from call counts.

Pair only complete applications with identical logical records across builds, including work and schedules. Report every exclusion. For offline replay, regenerate and validate the inputs, oracle, replies and work with no clocks. Recheck failures in their original pass order. Replay checks deterministic evidence. It cannot authenticate elapsed times.

## Execution

Use one quiet machine with regular GIL CPython 3.13 and 3.15, the same OS and architecture, automatic GC enabled and `PYTHONHASHSEED=280173`. Use nine fresh sequential processes per build, each taking 11 contiguous slots. In each process build the new native source once in a fresh temporary directory. Record size, SHA-256 and compilation duration. Time each configuration call separately in order Integrated, Portable, Native, Portable0, Native0, Forced. Each native call explicitly loads that binary using `Accelerator.from_native(program_path=...)`. Earlier calls can warm OS caches. Keep startup separate from stream comparisons. Never load a recorded binary for verification.

One job is one application, build, seed and traffic kind. Record one warm-up per method followed by ten scored rounds. Form the ten cyclic relabelings of `0 1 9 2 8 3 7 4 6 5`. Across these rounds each method occupies each position once and each ordered pair of distinct methods appears once as immediate neighbors, excluding round boundaries. Independently permute labels, warm order and round order by SHA-256 using application, seed, traffic and purpose. Use the same orders across builds.

Before every call rebuild the tuple containers, preserving sharing within an input and retaining immutable scalar leaves. Collect generation zero. Use `perf_counter_ns` around one whole function call. Include program creation, input conversion, changes, dependency maintenance, both computations, ranking, complete ordered replies and immediate release of local state. Stop with all replies live. Exclude generation, copies, reference evaluation, explicit collection, result checks, diagnostics and final reply disposal. Module setup and binding occur outside the call. Lazy imports within operations can warm during the excluded round. Automatic collection can run inside calls and cycles may outlive them.

## Analysis

Discard warm-up times. The fifth and sixth sorted measured durations sum to the doubled median. Divide control time by tested method time. Values over one favor the tested method. General takes the fastest per-job median among Direct, Frame and Across. Best also includes Special and the previous Integrated recipe. Both are hindsight comparisons, with ties resolved in listed order. Report both traffic kinds and builds, all applications and families, matched median sums, ratio of sums, equally weighted geometric mean of job ratios, extrema and unrounded wins, ties and losses. Retain every individual job median.

Use exact integer durations and rational products for overlapping application gates.

* **Ordinary** requires strict wins on both ordinary seeds on both builds.
* **Robust** requires Ordinary and no individual adverse ratio below 0.5.
* **Large** requires Robust and an ordinary two-seed product at least 4 on each build, equivalent to a geometric mean of at least 2×.
* **Strict** requires strict wins on all eight jobs.

A job is one stream. Small differences can come from run order or host noise. No result establishes an unconditional speedup.
