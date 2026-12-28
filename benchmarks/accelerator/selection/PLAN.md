# Fixed calibration on 99 published recipes

## Scope

Does a choice trained once per recipe repay its cost when four new whole jobs arrive? The primary comparison is **Tuned versus Reference for the first complete held cycle**, including preparation of the calibration examples. Keep Shape as a separately trained comparison. Report steady performance, results per load and the cost of supplying ready-made samples. Never choose a policy using held outcomes.

The [original examples](../recipes/PLAN.md), their application classes and both implementations were public before this study. The four fresh seeds exercise those generators again. The study tests within-recipe transfer. It does not sample unrelated applications. A matching mistake in both authored implementations can survive the checks.

Use commit `449b00615569122d9a5c7a6d6287177b04c6dc4d` for the portable Python package and all 99 `CODE/example.py` files. Check the prior recipe lock, package hash map and recipe hash map. Before running any recipe, freeze those hashes, this plan and all seven scripts. No replacements, new application code, changes to thresholds or timing-based reruns. The programs are trusted local code. Use one quiet machine, regular GIL CPython 3.13 and 3.15, `PYTHONHASHSEED=280173` and automatic GC. Run nine consecutive processes per build covering 11 contiguous slots each, A through CU in spreadsheet order.

## One complete job per call

A caller supplies an immutable sequence of 8–32 frames or a setup value paired with that sequence. A policy can inspect the complete job at dispatch, including the final frame. There is no access to subsequent jobs. Every method must return all frame answers in order.

| Arm | Whole-job behavior |
| --- | --- |
| Reference | The author's `direct(payload)` |
| Integrated | The author's `integrated(Accelerator(), payload)` with a fresh engine |
| Tuned | Choose between those two functions using one training group per recipe |
| Shape | Choose between those functions separately in two possible groups using the probe below |

Train Tuned and Shape independently once for each recipe and build. Never share their timing data or choose between these policies in hindsight. Use `Accelerator().tune` with only the integrated alternative, four rounds, minimum gain 10% and maximum loss 20%. Both implementations must answer every job. A decline, wrong answer or malformed value fails the recipe.

Shape ignores setup and compares the first and last frame. Different plain types fail immediately. Scalar values must agree. Sequences must have equal lengths. Empty sequences agree. A nonempty sequence compares positions 0, floor(length/2) and last, using each position just once. Require a strict majority. A string or bytes object compares the actual sampled elements. Recurse through at most two tuple levels. At a deeper tuple only the type and width must agree. The result is one boolean. No generator access, profile names, recipe identity or seeds enter this function. Compute the feature inside the clocked selector on every dispatch. An unseen group defaults to Reference.

## Training and held separation

Training seeds are **743912867** and **1260673619** in that order, local then turnover for each. Independently check the four training jobs against both paths. Order the two complete training runs by SHA-256 of format, recipe code and policy designation. Train each from regenerated samples. Purge Python's regex cache and collect generation zero before each training run. The package itself uses a reference warm-up, an alternative warm-up and four paired rounds per sample, starting with the reference for even sample index plus round and the alternative otherwise. It compares answers after each inner timer stops. Each calibration includes these warm-ups and checks.

Within each training group sum per-sample doubled medians. Choose Integrated only if its total is at most 90% of Reference and its individual time is at most 120% of Reference on every sample. Compute decisions independently from the raw logs with exact integer comparisons. Store the sample indices, group labels, method identities, every inner duration and group decisions.

Measure three disjoint costs with `perf_counter_ns`. First, generate the four sample jobs. Second, construct the engine and fit with `tune`, including all executions, group probes, comparisons, selection and bookkeeping. Third, release the temporary samples. These three costs sum to the full one-time charge. The package's internal elapsed time is a component of fitting and is reported separately. When examples already exist, count only the entire fitting call. Exclude the study's separate validity checks, evidence recording, imports and binding of the fixed reference and alternative functions.

Only after both selectors are fixed, generate held seeds **505736713** and **1930621193**, local then turnover for each. The group receives the job itself. No labels, model hints, cached answer or precomputed feature are passed to a selector. Record `name_for` separately for diagnosis. Each measured call to `apply` repeats the group decision and any input inspection. There is no further training.

## Held measurement and validity

Each held job uses one discarded warm-up per arm followed by four scored rounds. Use the four cyclic relabelings of `0 1 3 2`. Permute arm labels, warm order and row order by stable SHA-256 of the job, purpose and candidate. Every measured arm occurs once in each position and every ordered pair once as immediate neighbors within a row. Match schedules across builds. Keep all raw durations.

Regenerate and verify the immutable job before every call. Purge the regex cache and collect generation zero. Time the whole call from dispatch through any engine, program or index construction, all frames, ordered replies and immediate release of local state. Stop with the response live. Exclude generation of the supplied held input, explicit collection, answer validation and final reply disposal. Automatic GC can run inside a call and cycles may survive the stop. Calibration uses the package's own repeated calls on the same immutable sample. Performance can differ on regenerated jobs.

Follow the earlier recipe contract. Allow only plain tuples, bytes, strings, integers, booleans and None. Compare complete UTF-8 encodings of Python representations to preserve nested types. Inputs must be under 2 MiB and outputs under 1 MiB. Record hashes, sizes, frame counts and boolean features. Require eight distinct inputs per recipe. Check warm-ups and all measured outputs. Retain failure stages and completed fit logs. Pair only recipes with complete evidence and identical labels, inputs and answers across both builds. Real durations and fitted choices can legitimately differ. Keep all exclusions visible against 99.

## Reporting

Use the sum of the second and third sorted scored durations as twice the median. Ratios divide Reference time by method time. Above one favors the method. Report each held job and every loss, matched totals, ratios of sums, equally weighted geometric means, extrema, strict wins, ties, losses and repeated wins on both builds. Split local and turnover. Compare decisions with the faster of the two fixed paths on that job, recognizing that such a choice requires hindsight.

One cycle applies each of the four held jobs once per recipe. For a given policy let R and T be sums of doubled held medians for Reference and the trained method and C the calibration cost in nanoseconds. Project the ratio after n cycles as `nR / (nT + 2C)`. If R ≤ T the training charge never amortizes in that mix. Otherwise the first whole cycle at or below reference cost is `ceil(2C / (R − T))`. Show per-recipe costs and break-even points for both preparation assumptions, and repeat for the combined totals with one training charge per recipe. Report cycles 1, 10 and 100. This is a constant-mix projection. Small measured gaps can produce unstable estimates. No result guarantees future savings.
