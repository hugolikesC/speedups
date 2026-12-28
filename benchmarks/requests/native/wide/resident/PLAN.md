# Process memory of two checked native query engines

Compare the release builds of Masked and D on regular 64-bit GIL CPython
on macOS. The primary measure is the change in current process resident
bytes from just before making the engine to immediately after checking
and dropping the first reply. Measure address space and the lifetime
resident high-water mark separately. Collect no timings.

## Fixed matrix

| Case | Possible questions | Inputs | Requested roots | Reached questions |
|---|---:|---:|---:|---:|
| medium | 8,192 | 1,024 | 2,048 | 8,192 |
| sparse | 65,536 | 16,384 | 32 | 128 |
| partial | 65,536 | 16,384 | 2,048 | 8,192 |
| dense | 65,536 | 16,384 | 16,384 | 65,536 |
| wide | 1,048,576 | 16,384 | 32 | 128 |

Use the borrowed-answer case from [the allocation probe](../../memory/probe.py).
The medium and sparse rows duplicate inputs from the earlier tracer.
Each root visits a distinct four-question chain. Each question reads
one input, returning the larger of that input and the child answer
when a child exists. All possible questions are divided into four equal
layers. For each of the R requested roots take lane `i*s + i%s` for
`0 <= i < R`, with `s = lanes // R`. Partial uses that subset of the
dense fixture. The same inputs, requests, edit and reference answers
stay alive in each worker through release.

The plumbing check uses 512 possible questions and 128 roots for medium.
Sparse, partial and dense use 4,096 possible and 32, 128 and 1,024 roots
respectively. Wide uses 8,192 possible and 32 roots. Input counts stay
fixed. Keep these smoke observations separate from the full matrix.

## Isolation and operations

Build each engine once with the existing release helper. For every
case, engine and repetition create a fresh isolated interpreter. Run
one worker at a time, six repetitions for the full matrix and two for
the plumbing check. Visit cases in table order each round. Reverse the
order of the engines whenever the sum of the zero-based round and case
indices is odd. Reuse no live engine across observations.

Load the extension, disable automatic cyclic collection, preflight a
separate small case and prepare the requested fixture. Prime the kernel
sampler, check headroom and collect garbage before baseline. Record
the baseline, construction, first population and a second unchanged
request. Replace input 0 with 5,000,000 in an empty request, query
again, clear the cache, drop the engine and explicitly collect. Record
each step. Check and discard every returned tuple before reading memory.
Require immediate expiry of the engine weak reference. No tracer, patch
to the engine, read of unused slots by the harness or forced page
commitment enters the experiment.

## Reporting rule

Show raw byte samples in the record. Summarize with medians and the
observed first-population range. Form all changes within the same worker
before taking medians. Keep signed changes including decreases and zero.
Each lifetime peak includes startup, imports, input preparation, replies
and any earlier high-water mark. It can stay flat while resident bytes
change. Neither a rise after release nor a large reservation alone
establishes a leak. Make no statistical, throughput or cross-host claim.

Require normal system memory pressure at admission and completion.
Before constructing either measured engine require the worker's peak
plus the full Masked table and 32 MiB of margin to be below 250,000,000
bytes. Reject any sample whose peak reaches the limit. Abort on a failed
guard or wrong answer. Publish no partial matrix.
