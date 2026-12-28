# Can redesigns beat strong alternatives across applications?

Run a new matched comparison at every assignment from A through CU. The redesign authors were given the original target and its rival. The second application came from a separate exercise and may be familiar to prior contributors. Treat this as a fresh test of fixed implementations on different inputs. It cannot establish independence of the authors or data.

## Methods and enrollment

| Stage | Applications per seed | Required methods in warmup order |
| --- | --- | --- |
| Original | First, second, third, adverse | Direct, Strong, Optimized, Rival, Improved |
| Transfer | Ordinary, adverse | Direct, Strong, Optimized, Rival, Improved, Special |

Direct, Strong and Optimized are the original implementations. Rival is the separately authored competitor. Improved is the single redesign assigned to the target. Special is the transfer application's own implementation. Never select different redesigns by case. The principal control is the fastest median among **every other required method on the same job**, including Special on transfer. This favors the controls through hindsight.

Pin the driver and all available sources in [the target layout](README.md) by SHA-256 before measurement. Record every missing file as absent. Derive four distinct seeds in [100000, 999999], excluding the original screen's 361091 and 724763 and the challenge's 582461 and 917533. The earlier application seeds have seven digits. Canonically encode the table of 396 source pins as compact sorted ASCII JSON. For counters from zero in decimal, prepend `improvements-1/seed/COUNTER/`, interpret SHA-256 as a big-endian integer, take the remainder modulo 900000 and add 100000. Keep the first two eligible values for Original, then two more for Transfer. Use the same seeds on both builds. No search over seeds, retroactive replacements or dropping losses.

## Runs

Use GIL CPython 3.13 and 3.15 on one Darwin arm64 host with GC enabled and PYTHONHASHSEED=280173. Use a fresh process per contiguous batch, one worker at a time. Process all 99 targets in assignment order. Each batch has both stages and every method for each of its targets. Run Original before Transfer within a target, then in seed and application order within a stage. A job is one target, stage, seed, application and build. Visible smoke checks use seeds 1 and 2. Preserve completed batches and failures.

Validate the original literal contract. Inputs and outputs consist of nested exact tuples, ASCII strings, bytes, None, booleans and plain integers with at most 256 bits of magnitude. Maximum depth is 12 and each complete ASCII literal occupies at most one MiB. Direct on the excluded warmup supplies the reference. Compare complete literals, including every type and position. Check the input after each call, the source payload and all retained successful answers again at the end. Matching implementations can share a mistake.

Reconstruct a fresh immutable input before each call, preserving explicit sharing inside the call. Collect generation zero outside the clock. Measure the complete method call with `perf_counter_ns`, including detection, decoding, setup, data structures, computation, output and release of local references. Keep the returned value alive at the stop. Exclude module loading, generation, copying, validation and releasing the final reply. Cycle collection can be deferred. Each call is self-contained with no cache carried across calls.

Use one warmup followed by 10 scored orders for Original or 12 for Transfer. In method-index order start with 0, 1, n−1, 2, n−2 and continue alternating until all n positions are filled. Include its n cyclic relabelings. For five methods add each reversed row. For six methods add a second six-row square with labels 0 and 1 exchanged. Apply a common job-dependent hash permutation to labels and a separate hash permutation to scored rows. Each method occupies each position twice and every directed adjacent pair occurs twice. Each pair also appears in each relative order equally often. A failed slot stays empty, preserving pairwise precedence among surviving methods. Full position and adjacency claims require the complete field.

## Outcomes fixed before measurement

Use doubled medians, the sum of the two central scored nanosecond readings. Divide the fastest required control by Improved on the same job. Values above 1 favor Improved. A tie in a control's display label uses warmup order. Evaluate the four prior gates separately for every stage and build.

* **G** requires an ordinary geometric mean of at least 2×. The required product is 64 across six ordinary Original jobs, 4 across two Transfer jobs.
* **W** requires every ordinary ratio strictly above 1.
* **A** requires each adverse ratio at least 0.5.
* **D** requires a median ordinary fastest-control duration of at least 50 microseconds. The middle pair of sorted doubled reference times must sum to at least 200000 nanoseconds.

A **major** result passes all four gates on both stages and builds. A **robust** result passes W and A everywhere, without a magnitude or duration filter. Also count strict wins on all jobs, including adverse. These counts overlap. Keep the denominator of 99 and show the complete eligible intersection. Rank all complete codes by their weakest two-seed ordinary geometric mean over the eight family and build combinations. Break ties by the smallest adverse ratio and then assignment order. A large gain on one program cannot offset a weak family in this rank. Use exact integer or fractional comparisons throughout. Rounding applies only to display.

Treat a missing source or recording, failed required method, invalid generator or discrepancy between builds as an incomplete stage for that assignment. Keep exceptions, mismatches and successful prefixes for inspection. Do not rank partial evidence. An identical payload across both seeds invalidates that family on Original. In Transfer follow the earlier plan by retaining both planned weights and flagging the repetition. Secondary control-specific summaries require successful Direct, Improved and all named comparators on a job. Never replace a required control with an easier one for the main test.

Report results for both traffic types, the effects of strong prior algorithms, worst matched jobs, missed gates and failures. Do not pool raw times across stages as though they were the same applications. With many related comparisons, a narrow win or a very short call can reflect noise. Results are limited to these jobs, scripts and builds. They do not establish novelty or speed on arbitrary software.
