# When can a stable sort skip its second key?

Suppose a catalogue orders products by delivery day, then by a label that the caller needs to parse. Distinct dates already decide the order. For a short list of results, later dates may never matter. Does skipping those labels save time after paying for grouping, ordering and the final result?

This plan precedes timing. It covers portable Python given a tuple in memory. A separate launch test would need to include startup, imports and acquiring the data. The method is an application of established lexicographic sorting and lazy evaluation. No claim of algorithmic novelty is intended.

## Contract

Call `rank(rows, primary, secondary, limit=None)`. Return a plain tuple matching

```python
tuple(sorted(rows, key=lambda r: (primary(r), secondary(r)))[:limit])
```

Both callbacks are pure, deterministic, total and safe to skip. Each returns a homogeneous exact built-in int, str or bytes across the call. The two types can differ. Rows can be unhashable and unordered. Keep the actual objects and preserve input order on complete ties. The request is either all rows or a nonnegative exact integer, including values larger than the collection or the platform index size. Implementations under test must skip both callbacks for a zero limit and may call each at most once per input occurrence. No saved answers, input recognition, callback inspection, measurement inside a method or prior calls on behalf of a job.

## Sources and split

Fifteen independently written implementations are labelled DA through DO. Their authors receive directions about algorithms, no application files or timings. A separate group writes 99 small synthetic applications, A through CU in spreadsheet order. Each author gets a domain, target pattern of ties, input order, secondary cost profile and result count. They know the interface and purpose. These are designed tests. A group of variations on one sorting problem does not stand for a random sample of software.

Number the applications from 0 to 98 and let `g, h = divmod(i, 11)`. Use the 27 jobs with `(h - 4*g) % 11 in (0, 4, 8)` for development. Reserve the other 72 until the candidate choice is recorded. The nine blocks cover mostly unique keys, pairs, few groups, sparse repeats, one dominant group, medium groups, a single tie, groups of four on average and uneven groups. The designs are known. Do not inspect reserved source, realized keys or timings during selection. Receiving the sealed files, checking their names and recording digests is fine.

Each application produces rows from `make(n, seed)` with `seed = 604501 + i`. It defines its own limit and callbacks. The main size is 4,096 rows. Repeat at 64 rows as a secondary check on overhead. Keep the same seed across sizes. Qualify implementations on separate small edge cases and compare every measured answer to the reference by identity at each position. Include duplicate references, distinct equal rows, oversized requests, complete ties and unorderable payloads. Check callback budgets separately, without wrapping calls on the clock. Fix and record any input defect before collecting its timings. Do not remove a valid application or an inconvenient result. Record failing implementations and omit them from selection.

## Comparisons

- **Pairs** sorts on an eager two-field key. For a short request, slice before constructing the tuple.
- **Passes** stably sorts the secondary field first and the primary field second. Both use the callbacks directly.
- **Heap** uses `heapq.nsmallest` on a pair key for proper prefixes and the full Pairs sort otherwise. The import is paid in advance in this in-memory study.
- **Buckets** appends rows to dictionary groups, visits keys in order and breaks ties only in groups needed for output. Use the minimum when just one row is needed from a group.
- **Runs** sorts positions by stored primary values, then resolves the tied runs needed for output, including ties across the cutoff.

Use one process per stage and interpreter, on the same Apple Silicon Mac with standard CPython 3.13 and 3.15 builds. Run one ranking per observation with all per-call setup. The input, callbacks and modules are ready. Start `perf_counter_ns` immediately before invoking the selected function and stop when the result tuple has been returned. Leave ordinary garbage collection enabled. Input generation, checking and disposal of the returned answer are outside. The interpreter, allocators and hardware can warm. This experiment measures independent function calls with no trained state. It does not measure cold process launch or installation.

For development, interleave all eligible entries and five controls in four deterministic shuffled rounds per job and size on each build. Use all raw times including outliers. For each build and size, sum the within-job median times over the 27 jobs. Choose one eligible entry with the smallest geometric mean of its four totals divided by the corresponding Pairs totals. Break an exact tie by code. No combinations or per-job selection. Record the choice, source identities, schedule and development results before opening the reserved applications. The strongest control may also outperform the selected entry.

For confirmation, interleave that entry with the five controls in 12 rounds per job, size and build. Use two separately shuffled sets of six cyclic rotations so every method occupies each position twice. Commit the exact jobs, answer fingerprints, implementations and schedule before collecting confirmation times. Retain every completed round. If a run fails, identify the issue and disclose any restart.

## Decision

For each build, compare sums of 72 within-job medians on 4,096 rows. The primary target is a speedup of at least 1.10× against the fastest single fixed control on **both** builds. Also check the simpler goal of at least 1.20× against Pairs on both builds. Report the results against every control, counts of jobs won, ties and losses, the cost of the worst loss and the result at 64 rows. Show the sum of the best control per job as a hindsight comparison. Count secondary calls and compare to the number of rows in non-singleton primary groups intersecting the requested prefix. A saved callback need not imply less elapsed time. These are local observations and descriptive thresholds. They do not guarantee a win on a new job.
