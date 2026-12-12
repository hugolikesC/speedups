# How far should an edit travel?

Take a fixed acyclic network of pure computations. A small input edit might change every answer. It might also have no effect after one rounding step. Can a single execution strategy keep most of the benefit on both kinds of edits?

## Problem

An initial tuple of m values occupies slots 0 through m − 1. The j-th operation in the tuple of nodes is a pair of a callable and an ordered tuple of earlier slots. Slot m + j holds the result of applying the callable to those values as positional arguments. Callbacks are total, deterministic and side-effect free for the supplied data. Values are plain signed 64-bit integers, strings, bytes or None. Shared values are interchangeable by type and exact contents. A callable may be used at several slots or be unhashable. There are no restrictions on fan-out or chain length beyond available memory.

The client chooses an ordered tuple of output slots once. It then supplies complete edits as dictionaries of input index to replacement value. The first edit is empty. Each call must finish the updated tuple of targets before seeing any subsequent edits. An old result has to stay usable. Empty frames, repeated slots in arguments or outputs, redundant writes, input targets and unreachable nodes are valid. The caller knows both the graph and all edits. Deriving those from arbitrary Python programs is outside this experiment.

## Methods and timing

Compare eight methods. Two recompute from scratch with preplanned traversal, one over all nodes and one over the ancestors of the targets. Strategy A is a straightforward topological sweep with change tracking. Strategies B to F try different ways to reach affected nodes directly. All receive the same graph, targets, callbacks and edits. Include constructing each engine, initial computation, the complete stream and releasing the engine. Keep every output tuple until after the clock stops. Validate all values and types against independent full evaluation. Count callback executions in a separate run. Never time an instrumented callback. Exclude generation of the input data and imports. This measures CPU work in a single process on one machine.

For each stream run one untimed pass followed by eight timed rounds. Randomly permute the order of the eight cyclic shifts of 0, 1, 7, 2, 6, 3, 5, 4 with a fixed seed. Every method appears once in each position and immediately before every other method once. Use perf_counter_ns and PYTHONHASHSEED=280173. Record unsmoothed timings and fingerprints of all input structures, expected outputs, source files and callback counts.

## Selection and claims

Freeze the algorithm files before viewing the generators. Two streams in each family I to M, generated with seed 408983, form the development suite. Select the lowest sum of per-stream medians among A to F on CPython 3.13, breaking exact ties alphabetically. Commit the choice before looking at families N to S. Evaluate those six families with two streams per family and seeds 512447 and 809197. Use the same choice for all 24 test streams and a secondary run on Python 3.15. A family and its seeds share code. Treat them as related observations.

Report ratios of sums against the faster full traversal per stream, A, the best fixed candidate and the best candidate per stream in hindsight. Also give individual losses and wins. Any wrong answer must be disclosed, including the failing example. Repair and recheck before selection if needed. A final-test error disqualifies the faulty candidate from a success claim. Assign no claim of general dominance to this study. Even a completely unchanged result can require reading every input when edits are unknown.
