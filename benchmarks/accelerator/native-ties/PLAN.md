# Can two native methods pay for selective tie breaking?

This follow-up uses the same input split, order contract, sizes, seeds and clocks as the [portable study](../ties/PLAN.md). The portable entry [DC](../ties/entries/DC/README.md) was selected from the 27 development applications. Their results are known. The files for the 72 [reserved digests](../ties/reserved.json) have yet to be opened for selection. Both compiled methods were written independently without application code or elapsed-time results.

## Implementations

- **Radix** keeps the stable positions of rows through a primary sort. A large block of signed 64-bit integer keys can use counting passes on the bytes that vary. Other keys use stable merges. It sorts the secondary values of just the groups needed to settle the requested order.
- **Chains** links the input positions of each group in encounter order. A short prefix can use a bounded array of primary groups. Other jobs use a temporary lookup table. A long search in the table switches to stable comparison sorting.
- **Pairs, Passes, Heap, Buckets, Runs** are the [five portable controls](../ties/controls.py). **DC** is the sixth comparison. Both Passes and the underlying sorts of the other controls use CPython’s native list sorting. Passes supplies both callbacks to the built-in sorts directly.

These are comparisons of whole methods. They include Python callbacks and creation of the output tuple. They do not isolate the effects of using C, a different ordering routine or fewer callbacks. All eight implementations start imported and receive input in memory. Time one method call per observation. No state passes between calls. Run on CPython 3.13 and 3.15 on one arm64 Mac. Compilation, module import, application input generation, correctness checks and disposal of the returned answer are separate. Measure launch in a different study.

## Selection and decision

Compile the two extensions with the same release settings using matching CPython headers. Record each source and binary checksum. Require both to pass the [independent oracle](../ties/oracle.py) in strict mode. Check output identity, exact callbacks within eligible primary groups, zero work for empty requests and singletons, exceptions, keyword arguments and invalid inputs. For each application, separately count calls and verify every timed result. Every row in a non-singleton primary group intersecting the output must get exactly one secondary call. No other row may get one.

Run eight balanced rounds per development job, then 16 balanced rounds per confirmation job. Each block of eight is a seeded permutation and its seven cyclic rotations. The job order, expected results and schedules must be fixed before their timings. In each build and size, sum the per-job median nanoseconds. Select the native method minimizing the product of the four development totals. Ties favor Chains. Commit that choice and the source locks before opening the 72 reserved applications. No per-job selection or adjustment. Display both implementations and all controls even when the choice loses. A post-hoc fastest method is descriptive.

For each build on 4,096 rows, the primary test asks whether the selected method is at least **1.25×** as fast in total as the best single control among the six, including DC. It must meet that threshold on both builds. Also report head-to-head wins, ties, losses and worst loss, performance at 64 rows, the comparison to Pairs, and the total from choosing the best of those six separately on each job with hindsight. Keep every observation. Record any restart. All results are workload-specific.
