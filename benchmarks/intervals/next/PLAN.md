# One interval implementation across five families

## Hypothesis and lock

Can one general implementation selected by its weakest training family reduce end-to-end time across more than one application? Enroll up to 99 independently assigned candidates, A through CU. Freeze this plan, all harness sources, validation code and candidate digests **before** loading candidates or generating the study streams. Keep all missing and rejected assignments in the public register. Use a separate published choice before any transfer evaluation. The fixed algorithms may have been influenced by the original interval studies.

A candidate exports make(base, items, scan, join, identity, *, width=128, states=1). Its behavior on valid operations must match the [public contract](../API.md) for query, repeat, replace and clear, including ordered exact output types and large counts. The caller supplies the original Interval class as base. The same candidate must serve every family. Use opaque immutable items and contributions solely through permitted scans, joins and identity reuse. No callback inspection, special handling of known applications, timing, lookahead, global caches, or retained state between instances. A candidate may adapt to structural properties such as block width or request locality. Valid inputs permit removing validation overhead. No candidate is required to handle invalid operations or expose diagnostics.

Use a separate fresh module loaded from the unmodified [adapters](../adapters.py) for each entrant. Set its Interval binding to the candidate with base already bound. This isolates entrants even though the prior module loader caches imports. The Generic control uses the original class. Every engine sees the specification at construction and one request at a time.

## Development and eligibility

The development set comprises three profiles per original family, each with 64 requests. PRNG seeds are 383729 through 383737 in row order, using the group order below. Use Python's local Random. All nine streams obey the earlier family validators. The separate local references must match those validators before any candidate is evaluated.

| Group | Short | Reuse | Churn |
| --- | --- | --- | --- |
| sets | Top 8 of 2,048, small edits | Top 1 of 2,049, occasional changes | Top 24 of 2,305, alternating 48 and 512 edits |
| runs | 45 runs of 36–64 events per request | Four recurring counted runs on five states | 17 varying runs on 23 states |
| lookups | 40 short intervals per batch | 12 recurring wide intervals | Ten varying intervals over 2,081 values |

Before timing, check two interleaved engines on arbitrary ordered, noncommutative, nullable, type-sensitive and opaque summaries. Cover empty queries, clipped blocks, edited repeat powers, absolute offsets, duplicate replacements, clear, old replies and counts through 2⁶³−1. Use a separate eventually-periodic oracle for huge repeats. A 500,000-scanned-element guard per small opaque fixture bounds straightforward runaway expansion. Check every development reply immediately and again after engine release. Record failures by code and phase. Missing sources, declared exclusions and failures cannot be replaced after enrollment. Admit every candidate that passes. Any subsequent inconsistency aborts recording with the affected code and stream.

## Selection rule

Use CPython 3.13 for development. Give Generic and all eligible candidates one excluded pass followed by four complete measured passes per stream. For each of two blocks order the methods by SHA-256 of stream/block/method, then use the reverse. Every entrant has the same mean ordinal position. The shared Generic denominator is observed four times on each stream. This schedule does not balance every pair of neighbors.

Use **full** cost for selection. Divide the Generic median by the candidate median on each stream. For each family compute the geometric mean of these three ratios. Maximize the minimum family mean. Break ties by the larger geometric mean across all nine streams, then by assignment order A, B, …, Z, AA, …, CU. All families have the same size, so compare products of exact ratios of doubled medians. Record the full ranking and products. A score below one can still win. Never select on transfer time, transfer correctness or the second runtime. A failed selected candidate ends the comparison with no replacement.

## Transfer after choice

Keep the single chosen implementation fixed on CPython 3.13 and 3.15. Restore all 66 previously published streams of [the original panel](../PLAN.md), in original order. Verify the original study's source manifest and the three family records, choices, stream sequences, validators and answer digests. Use the original Direct, Basic, chosen family routine and Generic factories via the prior comparison module. Call the chosen family routine Family here. The fifth method is Selected, with the corresponding unmodified adapter.

Also use two families created separately from the candidates. Hold them outside training. Use seeds 626311 and 943991, with profile index 0, 1 or 2 added to each seed. Test all three profiles per family, 64 requests per stream, giving twelve more streams. No application-specific method is selected from results.

| Family | Demand | Predeclared methods |
| --- | --- | --- |
| ledger | Apply edits to signed cash flows. For each range return its net change, required opening reserve and first position of the lowest balance below zero. The interval engines receive opaque immutable contributions. | Direct scans the interval. Basic uses accumulated prefix totals rebuilt after changes. Family maintains flat summaries of 64-entry blocks. |
| affine | Apply state-dependent affine actions to a running register in order. Repeat at the same absolute position or query a range. Updates can replace individual action tables. Report every state and register after every command. | Direct visits each event. Basic caches state cycles. Family builds power tables for updated items as needed. |

Ledger profiles cover sparse edits with full queries, wide overlapping ranges and dense changes followed by short spans. Affine profiles cover long repeated actions, short changing runs and mixed ranges and repetitions. The reference uses independently computed prefix extrema or accumulated affine coefficients. Check every ordered tuple, including empty spans, duplicate edits and zero counts.

For each stream give Direct, Basic, Family, Generic and Selected one excluded warm pass. Score ten passes in a balanced schedule. Rotate offsets 0, 1, 4, 2, 3 modulo five by each possible start in hash order, then use the reverses. Each method occupies each position twice and each ordered adjacent pair occurs twice.

## Costs and reporting

Use ordinary GIL CPython, automatic collection enabled and PYTHONHASHSEED=280173. Collect before each stream and generation zero before each call. Use the [shared timing helper](../../bulk_trials.py). Start before construction. Record an intermediate timestamp after the first complete reply. Keep all answers alive through engine release and the final timestamp. Include construction, adaptation inside the engine, all processing, materializing each answer and engine release. Exclude source loading, partial factory binding, data generation, prior verification, explicit collection, checks and eventual reply disposal. Verify exact built-in return types, values and order after each complete run. Save raw nanosecond pairs and separate warmup fields.

For each interpreter report full and first-reply medians separately. The primary transfer comparison is Generic divided by Selected within each family on full cost. Also show Direct, Basic, Family and the fastest alternative median on each stream. Report sums, ratios of sums, geometric means of matched ratios, extremes, strict wins and all faster alternatives. No pooling across runtimes. The 66 prior cases were public. The twelve additional streams share two new designs. These are finite workloads, with no guarantee for arbitrary future data. Measurements do not include memory use or process launch.
