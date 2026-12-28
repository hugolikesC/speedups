# One fixed recipe on complete applications

Test a single portable Python accelerator across new synthetic applications. Each program receives a complete initial state followed by frames. Each frame contains field replacements and an ordered request list. The observable output includes every frame. There are no change hints for computed scores.

## Assignment and lock

Reserve A through CU in spreadsheet order, cycling PLAIN, WATCH, RANK from A. This gives 33 slots in each family. Each application supplies one `CODE/workload.py` with one fixed label, scoring code, a second-stage transformation, an ordinary stream, an adverse stream and its own online specialist. Authors know the task and the operation interface. Different programs may share useful structure. A shared host and repeated seeds do not provide independent samples of real-world software.

Use seeds 1 and 2 for visible checks. Hold back **15552943** and **86710781** for the measured comparison. Hash source bytes before importing any held module. Take a byte-for-byte snapshot of the three portable runtime files in the public package under `frozen/` so the experiment remains reproducible after future releases. Freeze the production entry point, ranking dependency, package initializer, this plan, controls, oracle, driver, record checker, software tests and report script. Freeze all workload identities and missing slots. Publish the lock before opening the submission panel. Do not replace missing slots or tune a method after seeing the comparison.

Use the [application contract](README.md). Generate twice and validate every input on all four seeds before admission. Require a stable label, a stable rank width where applicable, deterministic cases and distinct inputs for each seed within each traffic kind. Both kinds stay in the record even if an application supplies very similar conditions.

## Five complete implementations

| Method | Work |
| --- | --- |
| Direct | Apply every change to a local dictionary, invoke score then post on every request and emit all answers |
| Frame | Compute the final value once per distinct item in each frame and restore the original request order |
| Across | Cache final values by item and transformations by raw score for one stream. For changing fields, track readers in reverse sets and invalidate on effective replacements |
| Special | The application's own competitive online implementation, including its particular setup and internal logic |
| Integrated | The fixed public recipe below |

Use `Accelerator(capacity=4096, strategy="auto", verify=False)`. Start with `map(score)` for PLAIN and `watch(score, dict(initial))` for WATCH and RANK. Always use `then(post)`. For RANK also call `top(k())`. Supply `apply(items)` to the map or `apply(items, dict(changes))` to the watched operation, including empty change sets. Never choose a different accelerator recipe for a particular generator or traffic kind.

Direct, Frame and Across use `heapq.nlargest` over ascending positions for ranked output. Across can reuse the last ranking when the complete transformed vector is equal. Across has no capacity limit within a stream. Its reverse index can retain historical subscriptions until the corresponding field changes. That extra memory and the right to assume valid input make it a strong practical alternative. The accelerator pays for its own internal checks. The specialist can exploit domain-specific structure. No method may keep a cache between calls or precompute input-dependent structures before timing.

## Independent correctness

The [oracle](oracle.py) applies replacements before each query list. It computes both stages at every position, validates signed integer types and restricts each field reader to its live callback. It checks consistency of repeated inputs within a frame and repeated raw scores across the stream. For RANK the reference fully sorts positions by the pair consisting of the negated transformed value and the original position. This handles ties, repeated items and changing list lengths directly.

Check complete tuples and exact result types after every pass, including the saved replies to earlier frames. Require unchanged inputs. Record SHA-256 over the complete ASCII tuple representations, dimensions and work metadata. Preserve any failed admission with its phase. After admission a changed label, width, stream, oracle or execution failure invalidates that application. Discard partial timings and report the first failure. An incomplete application or a cross-build disagreement in task, answer or work evidence contributes to no paired timing statistic. Keep it visible against the full denominator of 99.

## Execution and timing

Use one quiet arm64 Mac, regular GIL CPython 3.13 and 3.15 with automatic GC and `PYTHONHASHSEED=280173`. Use one process per build or consecutive contiguous batches covering the same assignment order. Use the same partitioning on each build. Run seeds in listed order, ordinary before adverse. Do not repeat completed recordings to improve an outcome.

One job is an application, a seed, a traffic kind and a build. Use one excluded warm call per method followed by ten scored rounds. Take the five cyclic relabelings of `0 1 4 2 3` and the reverse of each. Vary the method labels, warm order and scored order independently using SHA-256 of the code, seed, traffic and purpose. Each method occupies each position twice. Each distinct directed pair appears as immediate neighbors twice. Orders match across builds.

Before each pass rebuild the tuple containers, preserving sharing within that input and reusing immutable scalar leaves. Bind only the code and family outside the clock. Collect generation zero before each scored call. Use `perf_counter_ns` around one whole function call. Include every input conversion, state initialization, dependency registration, score and post computation, update, ranking, ordered answer, and immediate release of local state. Stop while the complete response is live. Exclude imports, input generation, oracle computation, tuple copies, explicit pre-collection, checks, work diagnostics and final answer disposal. Automatic GC may run during a call and cycles can survive the stop.

## Work and comparisons

After the scored rounds use one additional unclocked pass. Count actual score and post calls in Direct, Frame and Across. For Integrated use the public batch statistics with the original functions, checking the reported input count for each frame. Record the chosen strategies. Special may implement a different algorithm without invoking either callback. Do not assign it a count. Work comparisons omit indexing, state tracking, ordering and output costs. They cannot replace elapsed-time comparisons.

For each method use the sum of the fifth and sixth sorted durations as the doubled median. Compare against each method, **General** for the lowest of Direct, Frame and Across on that job, and **Best** for the lowest including Special. These two use hindsight. A ratio divides the control median by Integrated. Above one favors Integrated. The principal comparison is Best on ordinary streams, checked against adverse outcomes. Show both kinds, both versions and each family. Report sums of matched medians, ratio of sums, equally weighted geometric means, strict wins, ties, losses, extrema and the identity of the lowest ratio.

Use exact doubled medians and rational products for every decision across both builds.

* **Ordinary** requires four strict ordinary wins, one for each seed on each build.
* **Robust** also requires every adverse ratio to be at least 0.5.
* **Large** requires Robust and a product of ordinary ratios at least 4 on each build, a two-seed geometric mean of at least 2×.
* **Strict** requires strict wins in all eight comparisons.

These counts overlap. Rank complete applications by the weaker ordinary two-seed product against Best, then worst individual adverse ratio, then assignment order. No timing floor excludes short jobs. Treat small differences cautiously. All comparisons concern the submitted synthetic task, the tested software and this machine.
