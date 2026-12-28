# Performance reports

These short reports describe the workload, the actual comparison and the point at which extra machinery stops helping. The timings apply to the inputs and machines described in each report. A storage ratio, a measured CPU time and a simulated schedule answer different questions.

Start with [which speedups we would use again](best.md) for the strongest results and the alternatives that come close. The [earlier highlights](highlights.md) include narrow wins and counterexamples. [What can a universal speedup promise?](universal.md) explains the limits of speeding up arbitrary programs and what the experiments actually measure.

## Installable package

- [Choosing when to reuse work](adaptive.md) tests one selector across unrelated workloads.
- [Choosing when to share work on unfamiliar batches](../benchmarks/universal/SUMMARY.md) tests nine policies, including 18 selection batches and nine final batches.
- [Does one policy beat seven fixed loops?](../benchmarks/confirmation/SUMMARY.md) follows a locked choice onto sixteen new batches and three versions of Python.
- [How slow can reuse become?](../benchmarks/map-stress/SUMMARY.md) challenges methods E and F with expensive keys and exact hash collisions.
- [Finding the limits of automatic reuse](../benchmarks/map-limits/REPORT.md) shows how fixed sampling and expensive keys can backfire.
- [Capping the cost of very large keys](../benchmarks/map-guard/SUMMARY.md) compares a guarded prototype with the package and plain mapping.
- [How much reuse fits in a bounded cache?](tracked.md) measures the installable mapper with generous and tight limits.
- [Which answers survive edits?](../benchmarks/changes/SUMMARY.md) tests dependency tracking across twelve streams and reports a later stale answer.
- [Giving two algorithms a turn](race.md) bounds extra steps on a single request.
- [Measuring the cost of sharing a request](../benchmarks/independent-races/SUMMARY.md) compares 27 tasks against individual methods.
- [Deciding when to prepare an index](queries.md) studies one-off and repeated queries on separate datasets.
- [Testing setup on a parcel log](../benchmarks/queries/SENSITIVITY.md) checks how calibration and window lengths affect the result.
- [Sharing simultaneous reads](flight.md) covers independent calls, grouping and a plain worker pool.
- [Which SQL reads are worth sharing?](../benchmarks/flight-transfer/SUMMARY.md) holds the repeated request count fixed and changes what it costs.
- [Exact range queries](ranges.md) compares sorting, selection, histograms and a wavelet matrix.
- [Utilization from booking histories](intervals.md) compares clipped sweeps, sparse tables and blocks.
- [When saving 1,151 calls makes a program slower](../benchmarks/batched-cache/SUMMARY.md) checks a batch dictionary against the standard library.
- [Which result would you evict?](lookahead.md) separates guaranteed savings in calls from end-to-end time on edits.
- [Search under uncertain costs](uncertainty.md) tests whether a nominal bound survives independent variation and shared charges.
- [Faster exact planning](planning.md) separates improvements to the search solver from the cost of preparing the full distribution.
- [Protecting a favorite search order](../benchmarks/weighted-search/SUMMARY.md) gives sharp work guarantees and tests them on 338 files.
- [How informative is a sample?](../benchmarks/sampling/SUMMARY.md) bounds the extra work of deciding between a direct loop and a cache.
- [Which check should run first?](../benchmarks/filter-order/SUMMARY.md) compares automatic filter ordering with all six fixed orders on unseen batches and real source text.
- [Choosing when to index time windows](../benchmarks/interval-transfer/SUMMARY.md) tests when to pay for a local index.

The [paired comparison](../benchmarks/README.md) measures newer implementations alongside the original package on the same machine.

## Standalone experiments

- [Updating an ordered calculation after a batch of edits](../labs/aggregates/SUMMARY.md) · [Code and commands](../labs/aggregates/README.md)
- [Testing a rounding tolerance with 64 low bits](../labs/arithmetic/SUMMARY.md) · [Code and commands](../labs/arithmetic/README.md)
- [Counting and weighing records across many filters](../labs/bulk/SUMMARY.md) · [Code and commands](../labs/bulk/README.md)
- [Find records without storing every line position](../labs/byte_scan/SUMMARY.md) · [Code and commands](../labs/byte_scan/README.md)
- [Cascade makes repeated queries cheaper on a fixed table](../labs/cascade/SUMMARY.md) · [Code and commands](../labs/cascade/README.md)
- [When quick proofs save time](../labs/certificates/SUMMARY.md) · [Code and commands](../labs/certificates/README.md)
- [Advancing a simulation without replaying every step](../labs/clock/SUMMARY.md) · [Code and commands](../labs/clock/README.md)
- [How many I/O jobs should run at once?](../labs/concurrency/SUMMARY.md) · [Code and commands](../labs/concurrency/README.md)
- [A faster way to answer route questions](../labs/connectivity/SUMMARY.md) · [Code and commands](../labs/connectivity/README.md)
- [Sending the changes to a document](../labs/delta/SUMMARY.md) · [Code and commands](../labs/delta/README.md)
- [A ready queue cut pipeline time from 482 ms to 103 ms](../labs/dependencies/SUMMARY.md) · [Code and commands](../labs/dependencies/README.md)
- [Reuse Unicode records when a document changes](../labs/documents/SUMMARY.md) · [Code and commands](../labs/documents/README.md)
- [Faster exact spelling and catalog searches](../labs/edit_search/SUMMARY.md) · [Code and commands](../labs/edit_search/README.md)
- [Choosing exact thresholds for a changing inspection queue](../labs/evaluation/SUMMARY.md) · [Code and commands](../labs/evaluation/README.md)
- [When is it worth trying a shortcut?](../labs/gate/SUMMARY.md) · [Code and commands](../labs/gate/README.md)
- [Count shared bytes once, then test the shortcut](../labs/grammar/SUMMARY.md) · [Code and commands](../labs/grammar/README.md)
- [When only a few files change, how much work can a history scan skip?](../labs/history/SUMMARY.md) · [Code and commands](../labs/history/README.md)
- [Minimum and maximum filters for wide image windows](../labs/image_windows/SUMMARY.md) · [Code and commands](../labs/image_windows/README.md)
- [Fitting a high-precision mean into less memory](../labs/means/SUMMARY.md) · [Code and commands](../labs/means/README.md)
- [How much does a C loop save when Python has repeated work?](../labs/native_batch/SUMMARY.md) · [Code and commands](../labs/native_batch/README.md)
- [Jump through long integer recurrences](../labs/orbits/SUMMARY.md) · [Code and commands](../labs/orbits/README.md)
- [Choosing an implementation from real calls](../labs/portfolio/SUMMARY.md) · [Code and commands](../labs/portfolio/README.md)
- [Exact percentiles across overlapping windows](../labs/range_native/SUMMARY.md) · [Code and commands](../labs/range_native/README.md)
- [Search distinct blocks once, even when priorities disagree](../labs/ranked_search/SUMMARY.md) · [Code and commands](../labs/ranked_search/README.md)
- [Search a repeated document header once](../labs/records/SUMMARY.md) · [Code and commands](../labs/records/README.md)
- [Reuse work when a data pipeline changes](../labs/replay/SUMMARY.md) · [Code and commands](../labs/replay/README.md)
- [Faster BM25 search on local text](../labs/retrieval/SUMMARY.md) · [Code and commands](../labs/retrieval/README.md)
- [Faster batch packing under two resource limits](../labs/scheduling/SUMMARY.md) · [Code and commands](../labs/scheduling/README.md)
- [Search both ends and cover each position once](../labs/shared_search/SUMMARY.md) · [Code and commands](../labs/shared_search/README.md)
- [When does a streaming parser pay off?](../labs/streaming/SUMMARY.md) · [Code and commands](../labs/streaming/README.md)
- [Group repeating records without expanding their joint period](../labs/structured/SUMMARY.md) · [Code and commands](../labs/structured/README.md)
- [Fast-forwarding a binary tape program](../labs/tape/SUMMARY.md) · [Code and commands](../labs/tape/README.md)
- [Should this batch use threads?](../labs/threadmap/SUMMARY.md) · [Code and commands](../labs/threadmap/README.md)
- [Do the work once, deliver every result](../labs/tools/SUMMARY.md) · [Code and commands](../labs/tools/README.md)
- [Faster JSON validation when most of a record stays the same](../labs/validation/SUMMARY.md) · [Code and commands](../labs/validation/README.md)
- [When exact vector search can skip 99% of the rows](../labs/vectors/SUMMARY.md) · [Code and commands](../labs/vectors/README.md)

## Supplementary methods and workloads

- [Before changing the algorithm, check the seventeenth key](../benchmarks/batched-cache/cycle/SUMMARY.md)
- [When a compiled cache beats the built-in one](../benchmarks/batched-cache/native/SUMMARY.md)
- [When the bigger cache wins](../benchmarks/batched-cache/native/confirmation/SUMMARY.md)
- [Fixing a 37× slowdown on a cache stress test](../benchmarks/batched-cache/native/stress/SUMMARY.md)
- [Which edits justify checking previous work?](../benchmarks/changes/retest/SUMMARY.md)
- [When keeping the previous answer pays](../benchmarks/changes/validated/SUMMARY.md)
- [How much repeated work is hiding in an import?](../benchmarks/confirmation/G/SUMMARY.md)
- [When does a repeated calculation pay for its lookup?](../benchmarks/confirmation/H/SUMMARY.md)
- [Similar repeat rates, opposite results](../benchmarks/confirmation/N/SUMMARY.md)
- [When a file is cheaper to inspect than to hash](../benchmarks/confirmation/O/SUMMARY.md)
- [Three ways to map a pure function over a batch](../benchmarks/confirmation/R/SUMMARY.md)
- [When a fast JSON writer really helps](../benchmarks/objects/next/SUMMARY.md)
- [Can a checked writer beat a specialist?](../benchmarks/pipeline/accelerated/SUMMARY.md)
- [Two changes that made the checked writer faster](../benchmarks/pipeline/accelerated/next/SUMMARY.md)
- [When checking the work costs more than doing it](../benchmarks/requests/native/SUMMARY.md)
- [A smaller cache and a faster cache won different tests](../benchmarks/requests/native/wide/SUMMARY.md)

## Additional workload tests

- [Can a file check stay fast after Python exits?](restarts.md) · [Run on a local Git repository](../labs/history/restart/README.md)
- [Does the Git shortcut work on other projects?](release-windows.md) · [Three release histories](../labs/history/restart/transfer/README.md)
- [Can the next commit be a surprise?](live.md) · [Run the streaming worker](../labs/history/live/README.md)
- [When every file changes](replacements.md) · [Generate controlled Git histories](../labs/history/live/churn/README.md)
- [A one-GiB job in a much smaller worker](live-next.md) · [Memory and timing evidence](../labs/history/live/next/limits/RESULTS.md)
- [Counting two bytes at once](bytes.md) · [Git sessions, buffers and primed files](../labs/history/live/next/scan/RESULTS.md)
- [A complete JSON document after every change](../benchmarks/record-output/SUMMARY.md) · [Methods and results](../benchmarks/record-output/README.md)
- [How far should an edit travel?](../benchmarks/graph-edits/SUMMARY.md) · [Methods and results](../benchmarks/graph-edits/README.md)
- [The shortcut was in the reply](../benchmarks/pipeline/SUMMARY.md) · [Methods and results](../benchmarks/pipeline/README.md)
- [Can yesterday's answer survive an edit?](../benchmarks/requests/SUMMARY.md) · [Methods and results](../benchmarks/requests/README.md)
- [A faster program before the first call](../benchmarks/imports/SUMMARY.md) · [Methods and results](../benchmarks/imports/README.md)
- [What happens when the input is already a dictionary?](../benchmarks/objects/SUMMARY.md) · [Methods and results](../benchmarks/objects/README.md)
- [Updating a complete answer after a small edit](../benchmarks/splices/SUMMARY.md) · [Methods and results](../benchmarks/splices/README.md)
- [Keeping a finite-state scan current after an edit](../benchmarks/automata/SUMMARY.md) · [Methods and results](../benchmarks/automata/README.md)
- [Reusing a computation when the only input is a fresh file](../benchmarks/revisions/SUMMARY.md) · [Methods and results](../benchmarks/revisions/README.md)
- [How far does the 223× result travel?](../labs/arithmetic/TRANSFER_SUMMARY.md)
- [Exact minimum and maximum filters for image windows](../labs/image_windows/TRANSFER_SUMMARY.md)
- [When a timetable change can skip route searches](../labs/replay/TRANSFER_SUMMARY.md)
- [What survives a change of corpus?](../labs/retrieval/TRANSFER_SUMMARY.md)

The [independent tests](../labs/CHALLENGES.md) include follow-up experiments and counterexamples. The [experiment catalog](../labs/README.md) lists the prerequisites and commands for running all checks.
