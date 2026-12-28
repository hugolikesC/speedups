# Does local first-fit repair transfer?

A previous exploratory comparison on chart annotation suggested that the [AH challenger](../challenge/AH/competitor.py) could beat both generic update methods and an independently written bitmap solver. That result motivated this test. The earlier programs, chart inputs and recorded durations have **zero weight** in the new panel. This is targeted confirmation of a mechanism identified in a larger screen.

## Freeze and sample

Use all 99 assignment positions A through CU. Each contributes a separately prepared use of the same dynamic placement operation with ordinary and adverse traffic. Require an application-specific competitive implementation in every slot. Do not change the AH implementation, route by data set or select a different policy for different applications. Exclude no cases because of performance. Record every missing source and method failure.

Before opening the application sources, freeze this plan, driver, checks, reporting code, three archived executable sources and the 99 new source identities. Read the held files as bytes for hashing only. A missing application receives a null pin and cannot be substituted later. Derive two distinct seeds from the table of application pins encoded as sorted compact ASCII JSON without a final newline. For counters starting at 0, prefix the bytes with `placement-1/seed/COUNTER/`, using decimal COUNTER. Interpret SHA-256 as a big-endian integer, take its remainder modulo 2³¹−10,000,000 and add 10,000,000. Keep the first two distinct values. They exceed the earlier six- and seven-digit seeds. Use both for each kind and build. Visible checks use only 1 and 2.

## Work and methods

A job consists of one application, one traffic kind, one seed and one Python build. See [the contract](README.md) for exact dimensions, integer ranges and output shape. All methods receive the complete problem and process replacements in order without consulting future edits. Every independent row asks for the earliest fit in a half-open range. A change does not reserve space. Return every complete frame in order, including the initial display and unchanged frames, and all final cells.

| Method | Implementation |
| --- | --- |
| Direct | [Original](../programs/AH/trial.py) full redraw after an effective write |
| Strong | Same source, recheck rows whose fixed search intervals contain the edit |
| Optimized | Same source, reverse dependency masks based on actual reads with a shared-cell fallback |
| Chart | [Earlier application specialist](../outsiders/AH/workloads.py) maintaining bitmaps by threshold and width |
| Special | Each new application's own online specialist, including its index construction |
| AH | [Original challenger](../challenge/AH/competitor.py) maintaining watched prefixes and repairing first fits locally |

Use all six unmodified. Every measured comparison requires all six valid complete runs and identical job evidence on both builds. A failure never relaxes the comparator. The headline ratio is the smallest median among the first five divided by AH's median on the same job. This hindsight control is called Fastest. Prior takes the fastest of the first four and measures how the additional specialist changes the comparison on the very same jobs.

## Correctness and diagnostic counts

Regenerate each case twice. Validate all plain types and bounds. For each frame independently threshold the current cells of each eligible interval into zero and one bytes. Search for the first all-one substring of the requested width. Use that absolute position, or None on failure. An oversized request is impossible even before constructing the substring. Compare all frames, row order, exact integer or None answers and final cells against this oracle after every call. Preserve successful answers until the job ends and check the input and saved values again. Store literal sizes and digests for inspection. Equality during a run uses complete values and types.

For each effective edit, count rows where a fit is possible by length and the interval covers the edited slot. Of these overlaps, count threshold crossings, potential local searches and actual answer changes. The first fit can improve only on a rise across the threshold strictly before the old start, or when no fit existed. Such a window must include the new slot. A fall can destroy only a winning window containing that slot. Earlier starts were already infeasible, and every surviving later start must lie after the hole. Rows need notifications only through their current winner's last slot or through the end if no winner exists. Earlier stale notifications affect overhead. The search count describes the two triggers above and omits initialization, membership checks, frame copies and the work inside each search.

## Timing

Use regular GIL CPython 3.13 and 3.15 on one Darwin arm64 machine with automatic GC enabled and PYTHONHASHSEED=280173. Run one process at a time in assignment order. Use whole-build records or contiguous partitions of nine or eleven batches. Within a target evaluate ordinary then adverse for the first seed, then both for the second. Do not retry a completed batch to improve a statistic.

Warm up in the table order. Then score twelve calls per method. Generate six rows by cyclic relabeling of 0, 1, 5, 2, 4, 3. Add six more by exchanging labels 0 and 1 in those rows. Apply a job-keyed hash permutation to method names and a separate hash permutation to the scored rows. Every method occupies each position twice. Each directed pair occurs twice in adjacent positions and appears in each relative order six times. A failed method leaves its remaining slots empty. Only complete jobs enter the comparisons.

For each call copy tuple structure outside the clock, preserving sharing. Collect generation zero. Use `perf_counter_ns` for one whole call, including all data-dependent setup, indexing, maintenance, materialization, final cells and synchronous release of local scratch. Keep the complete answer live at the stop. Exclude imports, generator execution, oracle, copying, checks, reporting and final answer release. The interpreter and processor can be warm. Cycle collection may occur later.

## Decisions

Use the sum of readings six and seven after sorting the twelve scored nanoseconds. All decisions compare exact doubled medians or rational products. Show sums of matched medians, their ratio, geometric means, extremes, strict wins, ties and losses. Report separately by build and traffic. Count the paired denominator for each traffic kind and the complete over-application denominator out of 99.

An application needs all eight jobs to receive a decision. Require the following gates separately on both builds against Fastest.

* **G** requires the product of the two ordinary ratios to reach 4, a geometric mean of at least 2×.
* **W** requires a strict ordinary win for each seed.
* **A** requires both adverse ratios to be at least 0.5.
* **D** requires the median of the two ordinary fastest-control durations to reach 50 μs, so the doubled times must sum to at least 200,000.

A major result passes all four tests. A robust result passes W and A. A strict result wins every job. Report these overlapping counts. Rank complete codes by the lower ordinary two-seed geometric mean across builds, then the minimum individual adverse ratio and assignment order. Also show cases where at least one answer changed during a job and those where none changed. This secondary check never excludes a job from the main counts.

Different applications share one mathematical operation and a common host. They are not independent random samples of ordinary programs. The study cannot establish novelty, a guarantee of speedup, or the absence of common implementation mistakes.
