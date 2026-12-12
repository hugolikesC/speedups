# Allocation study for six checked native query engines

Compare NativeDirect, Masked, A, B, D and E using the published
`native/memory/probe.py` synthetic case and measurement functions. Compile
each implementation with `wide/native.py`'s `compile_one` in a fresh directory.
Load one binary per isolated CPython process. No benchmark applications,
timing, automatic method replacement or fitted costs enter this comparison.

## Matrix

Run all combinations of 8,192 possible questions, 64 / 1,024 / 4,096 /
16,384 inputs, 32 or 2,048 requested roots, and borrowed or computed
replies. Add a larger sparse case with 65,536 possible questions, 16,384
inputs and 32 roots, again with each reply type. This gives 18 trials per
engine. Keep the same order for every process.

For a quick plumbing check only, substitute 512 possible questions, 64 or
1,024 inputs and 32 or 128 roots. The added sparse case then has 4,096
possible questions, 16,384 inputs and 32 roots. Report the mode explicitly.

Each root visits a chain of four distinct questions. Each question reads
one input and takes the maximum of that value and any child answer. In
borrowed mode the result can reuse an existing input integer. In computed
mode each level adds one. The input integers and initial and updated
reference answers are constructed before tracing.

All trials replace input 0 exactly once, with no requests in that batch.
Reconstruct the root IDs, check which chains read input 0 and require
exactly those outputs to change. The large sparse case changes the first
root alone. One edit can affect several roots elsewhere. Check each
engine against the reference before and after the edit and after clearing
and rebuilding. Require a weak reference to the acyclic instance to expire
when the instance is dropped in preflight.

## Measurement and interpretation

Disable automatic cyclic collection in each worker. Run the original
preflight before each trace, collect garbage, then start a fresh
`tracemalloc` session with one traceback frame. Keep its ten live-byte
checkpoints including baseline, setup, first reply held and dropped,
edit, refresh, clear, rebuild, release and explicit collection. Record the
cumulative high-water marks through the first reply and through release.

The primary comparison uses current traced bytes immediately after the
first returned tuple is dropped. Report the cumulative peak through
release for each case and the largest observed values at the remaining
stages for each method. Use raw counts without subtracting a baseline or
asserting a ranking. A maximum at one stage need not come from the same
case as another maximum. One trace per cell supports allocation accounting,
not statistical inference.

These are CPython-traced allocations. Native allocations that bypass
the traced allocators, stack storage, library loading, process overhead
and allocator slack can be absent. A large zero-initialized request can
also appear before the OS has committed all its pages. Do not infer RSS,
physical memory, a leak, a speedup or a generally optimal method.
