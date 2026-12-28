# Does learning memo keys pay for itself?

This fixed comparison tests the [CL mechanism](../ideas/CL/idea.md) on six synthetic streams, each with seeds **601317** and **984703**. We chose the designs after reading the algorithm. There is no selection stage and no holdout claim.

## Contract

Each input is a prebuilt event ID and a fixed-width tuple of bounded integers. A program binds a read-only catalog. Its entry function uses only integer subscripts to select arguments and invokes its pure numerical operation once. Every run returns a full ordered list of pairs containing the ID and the result. The same result must have identical values and types at every position. Output components are integers, tuples or None. Inputs and outputs use value semantics. There are no observable side effects, exceptions, identity tests, external changes, row escapes or reentrant calls. A new catalog or function requires a fresh instance.

| Stream | Rows | Program and variation |
| --- | ---: | --- |
| calendar | 2,048 | Find 90-minute openings over 20 half-hour slots from one roster or a pair of half-day masks. Cheap bit operations on a few active rosters with changing inactive data. |
| sensor | 1,536 | Summarize half-day or full-day sensor readings using a mean, nearest-rank 95th percentile and peak. Choose a primary or backup instrument. Reuse 24 possible selected windows. |
| rolling | 1,536 | Summarize the same kind of data on twelve instruments. Advance each window by one sample every sweep. Distinct arguments force fresh evaluations. |
| routing | 768 | Compute a least-time path on a static, directed 40-site grid with positive travel times. Choose an origin from two dispatch rules. The other location fields can change. |
| reroute | 768 | Use the same route calculation. Cycle across three dispatch rules with at most 54 learned path and argument combinations in total. This tests path churn despite a small effective working set. |
| stencil | 2,048 | Apply a weighted 3-by-3 smoothing kernel to windows from a repeating 8-by-6 intensity tile. Nine required accesses exceed the trace admission limit. |

## Methods

All methods bind the same program from the same factory and use the same list comprehension to assemble answers. All caches start empty with a 64-result capacity.

- **Direct** calls the ordinary program for every payload.
- **Payload** wraps that program with the standard C implementation of functools.lru_cache on CPython. The entire payload tuple without its event ID is already available, so this control pays no slicing or key function cost.
- **Hand** puts the same LRU around the numerical operation inside the program. The selected positional arguments themselves form an exact sufficient key. This prices the usual refactoring when the author knows which inputs matter. It may also identify equivalent requests across different control paths.
- **CL** wraps the unmodified entry function with Reuse. It discovers traces on misses and probes up to two paths. Successful reconstructions consume the ordered projection and dictionary lookup. Wide paths, evictions and the 96-call pause after 32 consecutive failures stay enabled.

The LRU controls and CL have different storage and replacement policies. Time ratios compare these complete choices. They cannot isolate pure key selection from the policies, implementation language or row representation.

## Procedure

Use ordinary GIL CPython 3.13 and 3.15 on one host with PYTHONHASHSEED=349001. For each stream in the order above, take the seeds in listed order. Execute one excluded pass in method order and eight scored rounds. Each block of four rounds shuffles rotations of the offsets 0, 1, 3, 2. Each method occupies each position once, and each ordered pair of neighbors occurs once per block. Rebuild every method every pass. Supply equal freshly allocated payload tuples per pass to avoid sharing any precomputed tuple hashes across methods.

Start perf_counter_ns before building the program. Capture setup immediately after building it and total after the complete output is produced and local program and cache references are released. The total includes setup, all projections, tracing, lookup, cache maintenance and answer assembly. Keep all answers through the end of the timer. Exclude imports, static data and event generation, payload copying, explicit collection before a run and correctness checks. The first core evaluation and any path discovery fall in total, outside setup.

Compare every result of every pass with a complete independent reference, including the excluded warm pass. Separately instrument core calls, keys and cache statistics. After all timing, make one additional pass per stream and method with tracemalloc and ordinary uninstrumented code. The original catalog and input list already exist. Measure live and peak traced bytes through the final answer with the program and outputs still present. Sample live bytes again with outputs retained after releasing the program. These figures exclude the preloaded inputs even when referenced by a key. They can include allocator and tracing effects. They do not measure whole-process memory.

Report per-stream total and setup medians using the mean of the middle two durations. Compare total costs by strict wins, ties, losses, worst and best ratios, geometric mean of the paired ratios and ratios of summed medians. Divide baseline by CL. Publish all cases, including the worst losses against each baseline and every comparison with Hand. The repetitions estimate these particular workloads and give no guarantee for other input distributions or machines.
