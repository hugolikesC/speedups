# Can a checked native TopK improve on two other C strategies?

Fix **Front** as the primary implementation for both panels before measurement. Compare it with the other native modes in the same build and with all five Python methods from the [original application protocol](../PLAN.md). There is no selection by data set, language comparison, build or cost boundary.

## Freeze and panels

* **Known** uses all 50 original RANK applications in odd assignment positions A through CU under `../CODE/workload.py`. Use new development seeds **5291741** and **8762309**. These designs are already known.
* **Fresh** assigns 99 new applications A through CU under `CODE/workload.py`. Use confirmation seeds **6491387** and **3246503**. A separate held directory may contain these same code folders. Each author supplies one application with one stream per seed. No ordinary/adverse split is inferred.
* Freeze source hashes and missing slots before opening the fresh panel. Hash the native source, shared build helper, loader, Python ranking module, AP engine, parent control and oracle code, local driver, tests, report, this protocol and both panels' workload files. The enrollment command only reads file contents. Known-only commands use the held hashes already in the lock. Preserve all assigned positions in the report.
* Visible checks use 1 and 2. No repair, tuning or post hoc switching of the primary method is allowed after opening the fresh panel. Run each recording once in assignment order on a quiet arm64 Mac. Use GIL CPython 3.13 and 3.15, automatic GC enabled, no optimized-away checks and `PYTHONHASHSEED=280173`. Each panel and interpreter combination gets a separate process.

## Online task

The application contract is unchanged. Each `cases(seed)` returns a plain one-entry dictionary mapping a stable label to `(initial, k, batches)`. Labels have 1–60 ASCII letters, digits, spaces or hyphens. The job varies by seed. Require deterministic generation from local randomness, plain immutable tuples and exact integers. All scores are in ±10¹². With n IDs and B requests the limits are 256 ≤ n ≤ 8,192, 1 ≤ k ≤ n, 4 ≤ B ≤ 64, nB ≤ 240,000, kB ≤ 80,000 and 60,000 total updates.

Each request contains distinct zero-based IDs as `(ID, replacement_score)` pairs. After applying all assignments, emit the complete tuple of exactly k IDs ranked first by decreasing score and then by increasing ID. An empty batch also requires a reply. Saved answers must remain valid. Every method starts with only the initial scores and k, receives a single batch per call and may retain its own state within the stream. No future requests at setup, persistent indexes, global mutable state or cached answers between calls.

## Implementations and validation

| Method | Algorithm or role |
| --- | --- |
| Sort | Stable descending sort of initially ascending IDs after every batch |
| Heap | `heapq.nlargest` in ascending ID order, with a saved reply for later empty batches |
| AP | Previous selected Python engine in `benchmarks/sets/AP/engine.py` |
| Special | Application author's own online `special(initial, k)` factory |
| TopK | Public checked Python implementation |
| Rebuild | Native `rebuild` control with the same selection routine |
| Order | Native `order` control maintaining the complete order |
| Front | Precommitted native `front` method |

Reuse the [parent Python factories and checks](../app_trials.py). Sort, Heap, AP and Special pay for `_validate_initial(initial, k)`, a plain tuple test per batch and `_validate_updates(initial, batch)` for every nonempty batch. Extra checks in a specialist are also charged. TopK and the three native methods perform their checks internally. Native construction calls `make(initial, k, mode)` with the mode positional. All methods expose `apply(batch)`.

Generate and check each job twice. Use the independent parent oracle sorting by `(-score, ID)` after every request. For every pass retain the complete ordered replies and check their exact types and equality after releasing the engine. Preserve missing slots and the first failing stage, seed, method and pass for a failed application. Discard its partial times. A failure on either build or disagreement in labels, input or output excludes that code from all paired summaries and remains visible in the denominator.

## Measurement

Build the extension once per recording in a new empty directory, then load it once. Report each duration separately. These are single setup observations. Imports, temporary directory creation and cleanup, stream generation, fresh tuple creation, answer checks and result disposal are outside per-job timing.

For each application run the two seeds in listed order. Before scoring use one excluded warm pass over all eight methods. Then use eight cyclic relabelings of `0 1 7 2 6 3 5 4`. Permute labels, warm order and scored rows using separate SHA-256 order keys for each panel, code and seed. Match orders across interpreters. Every method visits every scored position once and each ordered pair occurs as immediate neighbors once.

Create fresh input tuples and collect generation zero before starting each scored call. Record `perf_counter_ns` just before engine construction. **First** ends after storing the first complete answer. **Full** starts at the same time and ends after storing every answer and releasing the apply method and engine. This includes validation and setup. Automatic collection can occur during a call. Cyclic memory may survive release.

## Precommitted reporting

Use twice the median, the sum of the fourth and fifth readings in sorted order, independently for Full and First. The primary cost is Full on fresh applications. A ratio is the paired control median divided by Front. **Python** uses the minimum of the five Python medians, **Native** the minimum of Rebuild and Order, and **All** the minimum of all seven controls. These are hindsight controls per job and boundary.

Show each control, sums of paired medians, ratio of sums, geometric mean weighting each stream equally, extremes and strict wins, ties and losses. For a consistent win require every individual ratio above one on both seeds and builds. Count the subset of consistent Full wins also attaining a two-seed geometric mean of at least 2× on each build, using exact products and cross multiplication. No decision uses rounded values. Report the two panels separately.

For descriptive splits compare replacement pairs to nB, marking at most 1% as sparse. Mark k at most n/10 as small. Include every matched job regardless of these groups. Trials on synthetic streams from one machine cannot establish general speedups. Comparisons against Python mix language and algorithm effects. The matched C controls help separate those effects within this implementation.
