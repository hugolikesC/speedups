# A first batch on 99 new application tasks

## What gets measured

The primary comparison is the **sum of all first-call times for Direct divided by the corresponding sum for Map**, separately on each interpreter. Give every registered combination of application, shape, length and seed one job. Report an app's times only if it completes on both builds. Keep all 99 slots, including every exclusion and failure. An application with expensive work or a large batch can dominate that total. Also report the first seed alone, the individual cells, comparisons with the stronger controls, the number of wins and the largest losses.

This compares a fixed implementation against new tasks. It does not train, select among submitted applications or change the algorithm in response to results. Publish this plan before inspecting the new application implementations. Use only `speedups/first.py` from [commit 5687129](https://github.com/hugolikesC/speedups/commit/56871298ce456e170d211f638d7f6afc372f2138), with SHA-256 `170bcc8245d1fafb16d121a8f2d66fef6d3b4a1cc539def9b4e6ce118aecf9b6`. Keep the exact copy in `frozen/first.py`. Lock this plan, the driver, checks, analysis, frozen implementation and each `entries/CODE/application.py` by SHA-256 before collecting evidence. Mark missing files and public review exclusions with a reason. Never import excluded code. No replacement after locking.

## Applications

Slots run A through CU in spreadsheet order. For zero-based index i, i modulo three selects integers, text or bytes. Integer division by three followed by modulo three assigns simple, moderate or more expensive work. These are design prompts. They do not certify the actual cost of any operation.

Each submission supplies four pure Python functions.

* `label()` returns a short printable ASCII description.
* `unique(seed, n)` returns a deterministic tuple of n distinct valid items, varying with seed. Seeds are 1 through 2³⁰ and n is 0 through 8192. Plain integers are in 0 through 10¹². Plain text has 1–96 characters without controls or surrogates. Plain bytes have 1–96 printable ASCII octets.
* `convert(item)` implements a useful, straightforward operation. Its result is a plain integer of absolute value below 2⁶² or a plain string or bytes value of length at most 128. Use one result type throughout. Equal items must have interchangeable answers.
* `fast(items)` is the author's strongest practical first-call implementation, using domain knowledge if useful. It returns a plain tuple equivalent to applying convert in order, including every duplicate. It must handle any valid input order, fresh inputs, any mixture of seeds and empty batches.

The authors receive no implementation to tune against. No hidden tables, cached state, artificial delays, access to earlier calls or assumptions about the generator's order are permitted. Only trusted reviewed code runs. Executable evidence can catch particular mistakes, not certify every application contract.

## Independent batches

Use four seeds in order, 39835147, 171039173, 528142697 and 931804321. For each application and seed, generate 8,192 distinct items. Use a deterministic permutation of this pool, independent of the transformation and its cost. Make all combinations of lengths 16, 256 and 6,144 with the following shapes.

| Shape | Construction for length n |
| --- | --- |
| Repeat | Choose n/16 distinct items. Repeat each 16 times and shuffle. |
| Unique | Take n different items. |
| Change | Use a shuffled repetitive half followed by n/2 distinct new items. The first half uses max(1, n/32) distinct keys equally often. |
| Reverse | Put the same two halves in the opposite order, preserving order inside each half. |

Use a separate deterministic permutation for each length and seed. Shuffle the entire pool before each length. The seed, slot and length select the permutations. See the locked generator for the exact ordering. No item values or measured costs guide the construction. The different shapes and lengths can share values. The paired shift directions deliberately use the same multiset. The four seed sets give fresh batches and are not statistically independent observations of real traffic. Fail registration for an application if any complete batch repeats exactly.

## Methods and clock

* Direct returns `tuple(map(convert, items))`.
* Keys builds a fresh `dict.fromkeys(items)`, replaces each key's value with its converted answer and expands the ordered reply with `tuple(map(table.__getitem__, items))`.
* Map calls the frozen `map_once(convert, items)` with every type check, decision, block, table and output inside the call.
* Author calls the application's `fast(items)` on the same input.

Pair each method exactly once on each batch. Balance positions and ordered neighbors over the four seeds using the four cyclic relabelings of the order Direct, Keys, Author, Map. Apply a fixed offset by application, length and shape. Reverse each order on the second interpreter. There is no excluded warm-up or previous measured call on the same batch.

Use ordinary GIL CPython 3.13 and 3.15 on the same arm64 Mac, hash seed 280173, automatic garbage collection enabled and no optimization flags. Run one project measurement process at a time. Compile and import the trusted modules outside the clock, with new namespaces and code objects for each invocation. Bind the fixed function and reconstruct equal-valued caller inputs outside the clock, including separate materialization of text and bytes at each position where Python permits it. The algorithm may encounter interned small values. Collect generation zero before the clock starts.

Time the complete call using `perf_counter_ns`. Store the unrounded positive integer nanoseconds. Include all application-specific work from entering the bound operation to returning the complete ordered tuple. Keep the result live through the stop reading. Synchronous release inside the method counts. Deferred garbage collection can fall outside the clock. Interpreter startup, imports, creating the supplied input, validating results and disposing of the reply are separate. The question concerns the first operation within an interpreter, with the application and library already available.

## Validation and analysis

Before timing, register descriptors, complete ordered input and output fingerprints, distinct counts and any failures. Compute the expected conversion for each distinct generated item independently of all four solvers, then expand this oracle in order. Check the complete returned tuple, exact types, values, fingerprint and unchanged input after every measured call. Probe the API separately on visible synthetic examples and small mixed inputs from visible seeds 1 and 2. If a measured method fails, preserve the job, method, build and failure classification. Never substitute an answer, remove an outlier or rerun a slow call. Exclude the entire application from comparisons on both builds if any check fails on either.

Report totals, geometric means of individual paired time ratios, unrounded win/tie/loss counts, worst cases and ratios based on each cell's four-seed medians. Compare Map with Direct, Keys, Author and the fastest of those three on each job. That last baseline uses hindsight and may change with each input. Keep the two shift directions separate. Show breakdowns by length, shape and type and first-seed results. Preserve the raw records and exact comparison rules so losses are inspectable. Verification checks source and record consistency. Replay reruns independent calls and checks all outputs without validating the original physical elapsed times.
