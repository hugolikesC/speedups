# First use of a two-stage map on distinct inputs

## Primary comparison

When every raw item differs, can a general two-stage implementation save time on the first batch after imports? For each interpreter separately, divide the **sum of Direct nanoseconds across the full matched panel** by the sum for Portable, then by the sum for Bundled in a separate comparison. A ratio above one favors the method in the denominator. Every admitted application, seed, size and shape contributes once to each sum. Half the jobs have no repeated intermediate values. Keep them in both primary comparisons.

A very expensive application can dominate the elapsed-time sum. Also give absolute times, paired wins, ties and losses, application totals, the first seed alone, sums of five-seed medians and the largest observed slowdowns. No training, parameter search, discarded warm-up, outlier removal or selection of a method based on its recorded performance.

## Applications and inputs

There are 99 slots named A through CU in spreadsheet order. For zero-based index `i` use `(int, str, bytes)[i % 3]` for the raw type and `(int, str, bytes)[(i // 3) % 3]` for the intermediate type. Each of the nine ordered type pairs has eleven slots. Each application supplies `label()`, `make(seed, n, k)`, the pure callbacks `prepare(item)` and `finish(value)`, and the author's complete handwritten `fast(items)`. Every output of one application must have the same exact type. Valid scalars at every stage are plain integers from 0 through 10¹⁵ or plain strings and bytes of 1 to 120 printable ASCII characters.

Use seeds 46918471, 213685903, 412572881, 679130219 and 974836951, in that order. For each seed use sizes `n` of 16, 256 and 4,096 in that order. For each size use these two shapes in order.

| Shape | Distinct raw items | Distinct intermediate values | Occurrences per intermediate |
| --- | --- | --- | --- |
| Unique | n | n | 1 |
| Collapsed | n | n / 16 | 16 |

The complete panel has 30 jobs per application, 2,970 jobs and 14,850 first calls per interpreter. Job numbers start at zero within an application. The shape refers to the intermediate data. Final replies may contain further collisions.

Generate the reference in a separate application namespace. Before shuffling, check a plain tuple of exactly `n` distinct raw items. Check that at position `j` the intermediate is determined by `(seed, j % k)` across the entire grid and that each job has exactly `k` distinct intermediates. Apply `finish` to every intermediate. Shuffle aligned triples of raw item, intermediate and expected answer by a deterministic Fisher–Yates permutation keyed by slot, seed, size and shape. The integer generator is fixed in `study.py`. Reject duplicate complete caller tuples within a slot. Register SHA-256 over each ordered tuple's ASCII representation for all three stages. A method receives only the shuffled raw tuple and its documented callbacks. No method receives the shape, seed, cardinality, prepared tuple or reference answer.

## Methods

| Name | Complete operation inside the clock |
| --- | --- |
| Direct | `tuple(map(finish, map(prepare, items)))` |
| Keys | Make `values = tuple(map(prepare, items))` and `table = dict.fromkeys(values)`. Assign `table[key] = finish(key)` once for each key, then return `tuple(map(table.__getitem__, values))`. |
| Author | `fast(items)`, which may exploit application knowledge |
| Portable | `speedups.first.map_stages(prepare, finish, items)` |
| Bundled | `speedups.first.map_stages_bundled(prepare, finish, items)` |

Run independently on regular GIL CPython 3.13 and 3.15 on the same arm64 Mac with `-B -S`, `PYTHONHASHSEED=604129`, no optimization flag and automatic garbage collection enabled. Use a quiet host and record sequentially. For each application, size and shape, permute the five method labels by SHA-256. Read positions 0, 1, 4, 2 and 3, adding the zero-based seed index modulo five. Reverse the resulting row on 3.15. This visits each position once per method on each build. Each ordered pair of distinct methods occurs as immediate neighbors twice across both builds.

## Clock boundary and isolation

Freeze this plan, executable study sources, application hashes, package revision and Python and C sources, the two trusted native wheel and extension hashes, input layouts and answer identities before measurement. Check the archive contents, RECORD, interpreter tag, staged bytes and loaded module origins. Load the package and extension once per process. Restore fresh application, public map, control and caller code objects and module namespaces for **every observation**, including Direct. All method-specific callback lookups occur in the fresh caller.

Prepare each caller tuple anew from the original values, outside the clock. Copy each string by encoding and decoding and each bytes value via a new bytearray. Never hash the fresh objects, group them, inspect their preparation or compare them with the reference before the call. Keep all five tuples alive through each job and check separation afterward. CPython may share small integers and singleton characters or bytes. Intermediates are created by the actual `prepare` callback during the call. No harness cloning or prehashing of its returned objects is charged to any method. Intrinsic sharing or interning by a callback or runtime can still occur.

Collect generation zero. Read `perf_counter_ns` immediately before entering the caller and immediately after its complete result is available. Keep the result alive through the second reading. Include method and callback lookup, validation, any internal sampling, decisions, allocation, dictionary construction, computation and reconstruction of the ordered tuple. Include any lazy imports inside the public call and synchronous releases inside the method. Subtract nothing.

Exclude interpreter and package startup, wheel staging, extension loading, module creation, caller input generation, reference answers, result checks and disposal after return. Shared libraries, allocator state, deferred collections, specialization outside the recreated code and CPU or filesystem caches can persist. Effects of preparing the reference can persist too. These observations describe first calls after imports. They do not establish process launch latency. Small differences on tiny jobs are particularly sensitive to noise.

## Matching, validation and reporting

Keep every slot in the registry. Identify missing or excluded submissions and failed registration stages. Record registration drift, import failure, raised exceptions, changed input or incorrect answers. Compare the complete returned tuple with the reference after the stop reading, checking exact container and element types, values, order and length. Invalidate a recording on clock failure or lost isolation. Include an application in performance comparisons only if every method succeeds on all jobs on both builds. Keep all failures and reasons visible. Report an empty matched panel as such.

For each new method report ratios against Direct, Keys, Author and the other new method. Also compare with the minimum of Direct, Keys and Author on each job, explicitly labeled as a hindsight control. Count a strict win if the method takes fewer nanoseconds, a loss if more, and a tie otherwise. Report the two primary comparisons by shape, size, size with shape, raw type, intermediate type, type pair and application. Preserve the unrounded integer sums. For each method and comparison control report the largest slowdown factor and largest positive extra nanoseconds, breaking ties by spreadsheet order then job number. For the median analysis take the third of five observations for each application, size, shape and method before summing.

Verify the archived source, input and answer registrations, order, pairing, error states and positive integer timing fields without executing application code, loading a wheel or depending on Git history. Separately replay the jobs with a matching trusted wheel and check outcomes without recording times. Neither mode authenticates the provenance of a machine, binary or physical timing. These synthetic jobs share code and input structure. They cannot establish a universal speedup or independent sampling from real deployments.
