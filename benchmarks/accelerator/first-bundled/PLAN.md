# Bundled map on a first batch after imports

## Question and primary outcome

Once the application and extension have been imported, how long does a first batch take through the public wheel API? Compare `speedups.first.map_bundled` with four alternatives. Report the **sum of Direct nanoseconds divided by the sum of Bundled nanoseconds** on each interpreter separately. Above one favors Bundled. Include every admitted application, seed, size and shape once. Require every method on both builds to succeed for an application to count in these sums. Keep every exclusion and reason in the evidence.

An expensive application or a large input can dominate a sum. Also give unrounded costs, job win counts, medians across fresh inputs, the first seed alone, each size, shape, size by shape, key type, all application totals and the largest individual losses to every comparator. No parameter search, training, discarded warmup, per-job method selection or repeated invocation on the same batch.

## Frozen sources

Use all 99 slots from [the first map study](../first-maps/PLAN.md) at [74b4da8](https://github.com/hugolikesC/speedups/commit/74b4da8eb803cf6ccd43919784c580735fcefd12). Reuse the reviewed applications and [Direct and Keys](../first-maps/methods.py). Check their bytes against the original [registry](../first-maps/sources.json). The new observations use fresh seeds on a known suite. They cannot show performance on unseen applications.

Lock all 52 Python and C package sources from [5343073](https://github.com/hugolikesC/speedups/commit/5343073ba3b993817796d9cdc3b8dc14bacf8585). Freeze these hashes, the study code, this plan and the input and answer fingerprints before recording. Use a trusted, prebuilt native speedups-lab wheel per interpreter. Check the archive inventory, interpreter tag, metadata, RECORD, Python and C sources and imported module paths. Preserve each wheel filename, SHA-256 and native binary SHA-256 with its observations. Another build may have different metadata or machine code. Source equality alone cannot authenticate a binary.

## Jobs

Each slot supplies `unique(seed, n)`, an item transformation `convert` and a handwritten batch method `fast`. The three input types are exact integers, strings and bytes. All answers for one application share a single exact type. For each fresh seed, generate 8,192 distinct inputs and the independent ordered answer pool by applying `convert` to each input. Run this in a separate module from the timed callbacks. Fingerprint each batch and expected reply with SHA-256 over the ASCII representation of its tuple. Reject a duplicate complete input within an application.

Use seeds 12963143, 264841037, 475693231, 703151323 and 882341609, in that order. Use lengths 8, 256 and 6,144, in that order for each seed. Shuffle pool indices independently by application, seed and length. The [generator](study.py) specifies the permutations. Each length gives these four jobs in order.

| Shape | Construction at length n |
| --- | --- |
| Repeat | Shuffle eight copies of a single key at length eight, otherwise sixteen copies of each of n/16 distinct keys. |
| Unique | Take n distinct keys. |
| Change | Shuffle equal counts of max(1, n/32) distinct keys in the first half. Use n/2 new, distinct keys for the rest. |
| Reverse | Put the same two halves in reverse order, preserving the order inside each half. |

This gives 60 different batches per slot, 5,940 jobs and 29,700 first calls per interpreter before exclusions. Job IDs start at zero within each slot. Several batches can contain the same values. These synthetic jobs share code, distributions and an operating system. The seeds do not make them statistically independent samples of deployments.

## Methods and order

| Method | Call inside the clock |
| --- | --- |
| Direct | `controls.direct(app.convert, items)` returns `tuple(map(convert, items))`. |
| Keys | `controls.keys(app.convert, items)` builds a fresh dictionary, transforms each key and expands the ordered answer. |
| Author | `app.fast(items)` can exploit domain structure. |
| Portable | `speedups.first.map_once(app.convert, items)` uses the Python implementation. |
| Bundled | `speedups.first.map_bundled(app.convert, items)` uses the shipped extension. |

Use regular GIL CPython 3.13 and 3.15 on the same arm64 Mac. Record sequentially with automatic garbage collection enabled, no interpreter optimization flag, `-B -S` and `PYTHONHASHSEED=473933`. For each application, size and shape, permute the method labels by SHA-256. Read positions 0, 1, 4, 2 and 3, cyclically adding the zero-based seed index. Reverse that order on 3.15. Each method visits each position once per build. Each ordered pair of distinct methods occurs as immediate neighbors twice across both builds.

## What the clock includes

Stage verified wheel bytes in a fresh directory and load the package and `_fused` once per process. Before **each** observation, reconstruct a new caller tuple. Rebuild each text or bytes occurrence, including duplicates, by a fresh encode/decode or bytearray copy. Keep all five input tuples alive through that job. Check distinct object identities afterward, allowing CPython singleton characters and single bytes. Small integers may also be shared. Do not hash the fresh text or bytes for admission, reference comparisons or order before the method runs.

Recreate application, control, `speedups.first` and caller code objects and module namespaces from the locked sources before each observation. Collect generation zero. Start `perf_counter_ns` before entering the fresh caller function. It performs all callback and method lookups shown above. Include the public wrapper's own relative import lookup, validation, any sampling or table construction, the transformation and the complete ordered tuple. Keep the answer live through the stop reading. Record a positive integer number of nanoseconds. No elapsed-time subtraction.

Interpreter startup, module creation, loading the native binary, building the caller's input, checking the result and releasing the returned tuple are outside the clock. A synchronous release inside a method counts. Allocator state, deferred garbage collection, shared standard library imports, interpreter state, CPU and filesystem caches and effects of generating the oracle can carry over. Recreating code objects clears application-level specialization between invocations. It does not reset shared libraries or the machine. Balancing order limits one source of bias. It cannot remove scheduling noise, especially for eight items. These numbers cannot establish end-to-end launch latency.

## Matching and analysis

Require registration to match on every build. Compare each successful result with the entire expected tuple, including exact element types, and check the supplied values after the call. Record registration failure, drift, import failure, raised exception, changed input or wrong result. A clock reversal or unresolved interval invalidates the recording. Keep every attempt in each completed record.

For every comparator, count a strict Bundled win when its nanoseconds are lower, a tie on equality and a loss otherwise. Compute **Best** as the minimum of Direct, Keys, Author and Portable on the same job. Best uses hindsight. For the median analysis take the middle of five values for each method in each application, size and shape, then compare the sums of those medians. Take Best before the median. Separately select each control's largest slowdown factor (Bundled divided by that control) and largest positive extra nanoseconds. Resolve equal losses by the first slot in spreadsheet order and then the earliest job. Retain raw values when displaying rounded ratios.

Archive checks verify source hashes, item and answer registrations, method order, duration types, error states and pairing. Replay with a trusted wheel regenerates jobs and checks outcomes without collecting times. Neither path proves the origin of a machine, a binary or an elapsed time.
