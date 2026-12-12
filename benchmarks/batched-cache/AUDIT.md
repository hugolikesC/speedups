# What exactly does a limit of K mean?

We found a distinction in the [locked implementation](controls.py) after
publishing the [plan](PLAN.md) and before timing any application inputs.
We keep the original code, its source hash and the original comparison.

## Two different limits

Both explicit dictionary controls remove all but the desired K cache
entries before yielding. Neither reuses a result through an earlier output.
However, a generator local called `out` can keep the last output list alive
while the generator is suspended. This matters if the caller discards the
list and expects those answers to be collectible immediately. The last
row can hold many more than K answers. It is a real failure under a
physical release requirement. The active input list can also stay alive
during suspension. Reuse of either list by the caller must have no effect
on subsequent answers.

The original measurement collects all rows deliberately. It is well
defined as a comparison of logical cache membership and end-to-end time
with materialized output. We report that comparison unchanged. It cannot
establish a K-answer bound on retained memory. Any repair that also
releases the yielded row is a separate implementation.

## Eligibility and interpretation

For the application comparison, memoizing candidates must agree on every
answer, return distinct plain lists, obey one-pass iteration, keep the
exact LRU cache membership at boundaries, evaluate every absent distinct
key and make no more calls in each batch than ordinary LRU. This last
ceiling screens for speedup candidates. Some legal eviction policies that
retain the correct keys make extra calls. They are outside this screen.
Direct is the reference for values and always calls once per position.

The benchmark checks every supplied input and uses independent tests of
the boundary and contract. These tests do not prove arbitrary callback
behavior or enforce a byte ceiling. Timed evaluators are pure, total,
deterministic and return shareable values. The primary outcome is
descriptive even if the planned method loses. Remaining methods and any
later fixes are secondary. The physical lifetime finding remains in force
regardless of measured speed.

## Replay of time-dependent decisions

Method F samples elapsed time during its run. The replay checker originally
demanded identical counters from every implementation. Before screening
or timing the applications, we corrected the replay check for F to enforce
the same output, boundary, distinct-ID and per-batch work constraints
while permitting its actual path to change. All deterministic counters
must still match. No timing method or primary decision changed.
