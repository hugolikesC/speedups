# Performance reports

These short reports describe the workload, the actual comparison and the point at which extra machinery stops helping. The timings apply to the inputs and machines described in each report. A storage ratio, a measured CPU time and a simulated schedule answer different questions.

## Installable package

- [Sharing simultaneous reads](flight.md) covers independent calls, grouping and a plain worker pool.
- [Exact range queries](ranges.md) compares sorting, selection, histograms and a wavelet matrix.

## Standalone experiments

- [Counting and scoring many groups of records](../labs/bulk/SUMMARY.md) · [Code and commands](../labs/bulk/README.md)
- [Cascade speeds up repeated queries on ordinary Python rows](../labs/cascade/SUMMARY.md) · [Code and commands](../labs/cascade/README.md)
- [Advancing a simulation without replaying every step](../labs/clock/SUMMARY.md) · [Code and commands](../labs/clock/README.md)
- [A faster way to answer route questions](../labs/connectivity/SUMMARY.md) · [Code and commands](../labs/connectivity/README.md)
- [A 4.69× speedup on a pipeline with synthetic delays](../labs/dependencies/SUMMARY.md) · [Code and commands](../labs/dependencies/README.md)
- [Reuse unchanged records across document edits](../labs/documents/SUMMARY.md) · [Code and commands](../labs/documents/README.md)
- [Count each shared prefix once](../labs/grammar/SUMMARY.md) · [Code and commands](../labs/grammar/README.md)
- [Fitting a high-precision mean into less memory](../labs/means/SUMMARY.md) · [Code and commands](../labs/means/README.md)
- [Jump through long integer recurrences](../labs/orbits/SUMMARY.md) · [Code and commands](../labs/orbits/README.md)
- [Search a repeated document header once](../labs/records/SUMMARY.md) · [Code and commands](../labs/records/README.md)
- [Faster exact BM25 search on local text](../labs/retrieval/SUMMARY.md) · [Code and commands](../labs/retrieval/README.md)
- [Faster batch packing under two resource limits](../labs/scheduling/SUMMARY.md) · [Code and commands](../labs/scheduling/README.md)
- [Do the work once, deliver every result](../labs/tools/SUMMARY.md) · [Code and commands](../labs/tools/README.md)
- [Faster validation when most of a record stays the same](../labs/validation/SUMMARY.md) · [Code and commands](../labs/validation/README.md)
- [When a vector search can skip 99% of the rows](../labs/vectors/SUMMARY.md) · [Code and commands](../labs/vectors/README.md)

The [experiment catalog](../labs/README.md) lists the prerequisites and commands for running all checks.
