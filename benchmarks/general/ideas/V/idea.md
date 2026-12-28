# Share pipeline results and index only the layers an edit reaches

A change in one input can leave a wide pipeline nearly intact. Keep the last
job's intermediate values and immutable output tuple. Build a reverse
dependency index one layer at a time, on the first partial change that reaches
each layer. Stop when the values agree. Switch to a direct pass over the
remaining layers when every input to the next layer changed.

## Contract

`Pipeline().apply(plan, source)` returns the complete final row in plan order.
Reuse the instance for consecutive jobs. A plan is a nonempty immutable tuple
of layers. Each layer is an ordered tuple of `(operator, input_indices)` pairs.
Each operator takes a tuple selected from the preceding row, in the declared
order with repetitions. The first row reads the source tuple. Use valid indices
and plain integer values throughout. Operators must be pure, total, independent
of execution order and fixed for the lifetime of the plan. Calls are sequential.

The engine holds a strong reference to the plan. A different root object or
source arity forces a full rebuild. Give every change in code, configuration
or wiring a new immutable root, or put the changing parameters in the source.
A freshly built equivalent plan is a safe miss. In-place changes to captured
state would make reuse unsound. Source changes are discovered by exact slot
comparisons. There are no hashes, revision numbers or supplied edit hints.

## Why reuse is exact

For a partial change, follow the changed slots' reverse lists and mark each
consumer once. Read all its arguments from the updated preceding row. Every
unmarked consumer has identical inputs. Propagate only unequal results and
clear the marks. Induction gives the same row as a full evaluation at every
layer. An empty change list certifies the entire remaining suffix. A direct
suffix refreshes every retained row it crosses. Scheduling within a layer
may differ, but positions and argument order are fixed. Publishing a tuple
isolates earlier answers from later slot writes.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here with CPython
3.10+. The demonstration checks every full answer against direct evaluation
and rechecks saved answers after releasing the engines. A separate closed-form
oracle covers all 6,561 ordered transitions between 81 small inputs.

The first three traces each have a cold job, eight one-slot edits spaced ten
jobs apart and 72 unchanged jobs. All counts include cold work. **Last** caches
only the last complete answer and stops comparing at the first source difference.

| Application | Layers | Cold calls | Direct calls, 81 jobs | Last calls | Reuse calls | Last / reuse source tests |
|---|---:|---:|---:|---:|---:|---:|
| 64 invoice lines to 16 orders | 8 | 224 | 18,144 | 2,016 | 288 | 9,660 / 10,240 |
| 12 × 12 pixel smoothing | 14 | 2,016 | 163,296 | 18,144 | 5,274 | 10,844 / 11,520 |
| 64 parallel completion schedules | 18 | 1,152 | 93,312 | 10,368 | 2,294 | 4,860 / 5,120 |

Removing all repeats leaves nine jobs. Direct then has the Last call counts
above. Reuse calls stay unchanged. Both caches avoid the same 72 full source
comparisons. The extra source tests for reuse remain 580, 676 and 260.

| Reuse cost | Buckets / flags / reverse entries built | Reverse visits | Candidate tests | Changes propagated | Output slots copied |
|---|---:|---:|---:|---:|---:|
| Invoice | 336 / 224 / 336 | 64 | 64 | 62 | 112 |
| Smoothing | 2,016 / 2,016 / 10,080 | 9,070 | 3,258 | 1,997 | 1,296 |
| Schedule | 1,152 / 1,152 / 2,304 | 2,036 | 1,142 | 1,115 | 448 |

A two-job schedule test changes a noncritical release. Two first-layer
comparisons suffice after the 1,152-call cold pass. Only 128 of 2,304 reverse
entries are built. A separate 18-job test changes argument order, code and
wiring with identical inputs, then rolls back and varies source arity.

## Cost and failure cases

- Cold evaluation stores one slot per node plus a row pointer per layer.
  No reverse lists are built. Both caches retain the plan, source and output.
  Reuse additionally retains the rows and the indexed prefix shown by
  `tables`. Each indexed layer costs one bucket per input, one flag per node
  and one entry per dependency. Resetting or discarding this state can release
  that much work again. No previous generation is kept by the engine.
- Each same-plan, same-arity job compares all sources and collects `deltas`
  indices. Each `visit` reads a flag. Each `test` accounts for one queue
  insertion and removal by iteration, two flag writes and a result comparison.
  Each `push` appends a changed index. The executable also reports layer
  visits, ordered operand gathers, row writes and output tuple slots. Temporary
  queues scale with row width. Publishing a changed final row copies its full
  width. Counts describe logical operations, excluding instrumentation, test
  generation and verification.
- Break-even depends on operator cost. Against Last, the invoice trace avoids
  1,728 calls, 2,592 operand reads and 32 output slots. Their cost plus avoided
  row writes must cover 580 extra source tests, eight source indices, index
  construction and release, the queue work above and additional storage.
  Tuple equality in an optimized Last can also be cheaper than a Python loop.
  These counts establish no elapsed-time gain.
- A common offset changing every job reaches every lane. All three methods
  need 6,912 calls over nine jobs. The dense cutoff limits indexing to one
  layer but still adds 512 candidate tests. With just one unaffected lane,
  reuse saves only 96 calls and incurs 6,048 tests and 6,048 visits. If all
  sources change, the direct fallback builds no index but still collects
  520 indices. It can also miss an early convergence after rounding. Prefer
  direct evaluation for one-off jobs and Last for repeat-only workloads.

## Related techniques

Memoization, dependency tracking in build systems, spreadsheet recalculation
and change propagation in self-adjusting computation are established ideas.
This experiment combines one retained result, lazy reverse lists, equality
cutoffs and a density check at each layer. It makes no novelty claim.
