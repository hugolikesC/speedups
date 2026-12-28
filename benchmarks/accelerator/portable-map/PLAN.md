# A first batch that changes character

Can a portable algorithm find repetition that begins late without paying too much for distinct items? In the [previous comparison](../first-maps/CALLS.md), a prefix test missed every opportunity in the Reverse batches. This study compares general alternatives, including their decisions, on the first and only call. This is follow-up research on a known application pool. Candidate authors receive no application, input, seed or earlier implementation in their instructions. Some authors previously contributed an application. Use a new pool in future work to test transfer.

## Registration

Keep 99 candidate slots A through CU, with the single function `run(function, items)`. It receives a pure deterministic function with immutable answers and an exact tuple. Return the exact ordered tuple of results. Only a homogeneous tuple of plain integers, strings or bytes may bypass calls, in first occurrence order. Other inputs require direct evaluation, even when different types compare equal. Raise `RuntimeError` for a callback's `StopIteration`. Use no calibration, hidden caches, reflection or precomputation. Limit the reuse lookup to 4,096 distinct keys at a time. The module contains only ordinary function definitions and an optional docstring.

Register the plan, programs, validators and [application sources](../first-maps/README.md) by SHA-256 before collecting times. Review submissions and run deterministic probes, including errors, custom keys, switches in traffic, collisions and a long input. Retain every rejection and reason. No substitution after registration. A failed probe or output on either Python removes a candidate from both. Probe success is evidence on the tested examples. It cannot guarantee compliance on every input.

## Selection and independent calls

Use all 99 first-maps applications in spreadsheet order. Split the eleven successive groups of nine, each containing each combination of item type and intended difficulty once. Groups 1, 5 and 9 are development, leaving 72 applications for confirmation. The workloads and selection rule below are fixed before collecting times.

Use regular CPython 3.13 and 3.15 on the same arm64 Mac, with `PYTHONHASHSEED=284193`. Keep garbage collection enabled. For each app generate a fresh pool of 8,192 distinct valid keys per seed. Randomize the pool independently of the transformation. Use a single seed of 60419383 for development, and 192704953, 509718377 and 798214741 for confirmation. Use lengths 16, 256 and 4,096 with four shapes per length.

* **Repeat** uses n/16 keys, shuffled after 16 copies of each.
* **Unique** takes n distinct keys.
* **Change** shuffles a repetitive half of max(1, n/32) distinct keys and appends n/2 different new keys.
* **Reverse** swaps exactly those two halves.

These are 324 development and 2,592 confirmation batches per Python. Compare with Direct, Keys and the previous Map from [first-maps](../first-maps/PLAN.md). Also keep the application's own optimized Author as a reference. Direct and Keys can rely on the input type. Candidates must still check if reuse is safe. Use a deterministic shuffle of methods for each job. Each method receives a new application and implementation namespace and an equal input rebuilt for that call. Copy strings and bytes without hashing their contents before invocation, subject to the interpreter's singleton handling. Hold other inputs and the independent expected answer outside the timed call. Include all lookup, sampling, conversion and output construction through the full return. Exclude process startup, loading modules, preparing caller data and checking answers. Clocks can share operating system state and allocator history.

Select the five qualifying candidates with the smallest sum of elapsed nanoseconds over both development builds, breaking exact ties by spreadsheet position. Lock that order and both development recordings before confirmation. Report all failures, even for the development leader. Do not retune or replace it if it fails confirmation.

**Primary comparison.** For the first development choice, divide the sum of Map times by the sum of candidate times on all confirmation jobs, separately by Python. Also report this ratio for Reverse, Unique, Repeat and Change. Give totals against Direct, Keys and Author, win and loss counts and worst regressions. A ratio over one favors the candidate. The confirmation table is advisory. Production use requires a public wrapper, a separate correctness review, and fresh tests of the actual installed path.
