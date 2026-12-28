# Combined examples and the cost of using them

## Scope and freeze

These examples were designed to exercise the public Accelerator. Each author supplies both application paths and two generators, one with plausible locality and a turnover stressor. A fresh seed varies those same designs. This is a demonstration and integration check with a wall-time comparison. It cannot establish generalization to independently drawn applications.

Before running an example, pin this plan, the scripts, every Python source in the frozen v0.17.0 package and all available `CODE/example.py` files by SHA-256. The 99 fixed slots run A through CU in spreadsheet order. Keep missing slots and any predeclared review exclusions in the manifest with public reasons where applicable. Review the code before execution. The harness assumes trusted pure Python and provides no sandbox. No native build or load, parameters inferred from timings, repaired candidates, outlier removals or best-of-seed selection.

## Admission

Run seeds 1 and 2 on regular GIL CPython 3.13 and 3.15 on the same arm64 macOS host. Use hash seeds 280173 and 813941 respectively for these two checks. Each example supplies a short ASCII label and deterministic inputs in local then turnover order. Validate the frame count, exact plain types, representation sizes, regeneration and variation across profiles and seeds. An input is an 8–32 element tuple of frames or a pair holding setup and such a tuple. Inputs and replies use only exact tuples, strings, bytes, integers, booleans and None. Bound the UTF-8 encoding of their Python representations to less than 2 MiB per payload and 1 MiB per whole reply.

Check the complete answer tuple, in order, from the ordinary path against five fresh engine calls. Use default, forced reuse, forced direct, default with verification and verified reuse at capacity 3. Each path returns one answer per frame. For these restricted immutable types the representation distinguishes nested types, including bool versus int, and all values. Compare the actual representation bytes and retain digests. Require identical input and output evidence across builds for admission. Record any missing entry, failure or disagreement. An exception, malformed answer or mismatch on either build excludes that recipe from timing.

This establishes agreement with the author's ordinary solution on exercised data. Matching bugs on both paths, missing domain work and unrepresentative examples remain possible. Some explicitly selected operations retain their own behavior under all policies, including verification.

## Fresh comparison

Use the previously untried seed 1782439619 once for each profile. On both builds set `PYTHONHASHSEED=280173`. Before each comparison check the ordinary solution against a fresh `Accelerator(verify=True)` outside the clock. The fresh payload must differ from both matching admission inputs. Check every result, including all warm-ups. A fresh profile failure stays visible even if the other profile succeeds. A paired comparison requires complete measured data, matching payload and answer digests, sizes and frame counts on both builds. Duplicate fresh profiles invalidate the pair of profiles.

| Digit | Method | Call |
|---|---|---|
| 0 | Python | `direct(payload)` |
| 1 | Auto, primary | `integrated(Accelerator(), payload)` |
| 2 | Reuse | `integrated(Accelerator(strategy="reuse"), payload)` |
| 3 | Policy | `integrated(Accelerator(strategy="direct"), payload)` |

Time complete calls in an imported, warmed process. Regenerate and validate the immutable payload before each invocation. Purge Python's regex cache and collect the young generation before starting the timer. Measure elapsed nanoseconds using `perf_counter_ns` from dispatch through all engine, program and index construction, every frame, full answer assembly and synchronous release of local references. Keep the complete reply live to the stop. No application state carries across calls. Interpreter warm-up and lazy module imports can benefit subsequent calls. Deferred cycle collection can fall outside the boundary. Imports, data generation, prechecks, answer validation and reporting are separate work. The API returns a whole stream, so there is no first-frame latency metric here.

For each slot and profile use one untallied quartet, then four measured quartets. Fixed digests permute method labels and row order in the Williams design 0132, 1203, 2310, 3021. Each method appears once in each position. Within the four measured rows every ordered pair of distinct methods appears as neighbors once. Use identical schedules across builds. Prefer nine contiguous parts of eleven slots on each interpreter, alternating the starting build. One complete run or another equal contiguous partition is acceptable if fixed identically on both builds. Run one process at a time.

## Report

Compute twice each median as the sum of the middle two readings from the four measured passes. A win for Auto requires a strictly lower median. Use exact integer comparisons for wins, ties and losses. Report paired costs and geometric means of per-stream Python / Auto, Reuse / Auto and Policy / Auto separately by build and profile, plus cumulative median milliseconds, extremes, both-build consistency and per-example ratios. Show every exclusion or incomplete pair. Each stream gets equal weight in its own profile. Small observed gaps can reflect noise. A forced policy can still retain explicitly requested indexes, so Policy and the authored Python solution answer different performance questions.
