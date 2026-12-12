# Can a small compiled loop make delayed eviction useful?

The [original batch study](../SUMMARY.md) established that its Python
dictionary saved calls but lost elapsed time against a built-in LRU at
16 entries. Our next test keeps that policy and moves just the list
processing and trimming loop into a C helper. This is a follow-up on
already public workloads. Two new source workloads will be measured
separately. The planner and evaluators see no future list.

## Decision fixed before timing the compiled methods

Compare the small C helper, called **flat**, with Python's built-in
`functools.lru_cache` on the twelve published applications using both
seeds and 16 entries. Use the sum of paired medians on CPython 3.15 as
the primary comparison. Repeat at 64 entries and on 3.10 and 3.13.
Include the earlier two Git workloads, and separately test the two new
workloads on the same settings and interpreters. Other comparisons are
secondary. All results are descriptive.

The roster includes the original direct, built-in LRU and OrderedDict
controls, the packaged Python mapper, the flat helper and a second native
design called **chain**. If the second design cannot pass the screens,
record the failure and leave it out. Do not replace a failed primary.
Both compiled loops must pass the functional and boundary checks, use
only the current list as temporary space and match the minimum evaluation
count of the Python scratch implementation on every reported observation.
Check output reference lifetime on ordinary GIL-enabled CPython.

Use the same Python driver and clock for every method. Start before cache
construction and finish after all ordered answer lists are produced.
Exclude compiling and loading modules, input preparation and checking
the answers. Disclose those exclusions. Use two warmups followed by
twice as many measured rounds as admitted methods, balancing each
position and immediate neighbors. Preserve all timings and every loss.
Report per-stream comparisons as well as totals. The work count is
measured in its own run. A faster helper for this contract cannot imply
that compiling arbitrary Python programs gives the same effect.

The two new tasks are maintained independently of the timing runner.
Record their source and input digests before timing. The measurement
machine uses macOS and ordinary CPython. A compiler and Python development
headers are optional requirements of this experiment, separate from
the installable package.
