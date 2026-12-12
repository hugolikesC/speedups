# Stress tests for automatic batch reuse

Read the [summary](SUMMARY.md) for the main findings. These synthetic tests were designed **after** the [original comparison](../universal/README.md) became public. They examine failure modes, with no changes to the policies or the original selection.

## Reproduce

Run from this directory in the repository with Python 3.10 or newer. The standard library and sibling sources suffice.

```sh
PYTHONHASHSEED=280173 python3 -B check.py
PYTHONHASHSEED=280173 python3 -B bench.py --quick
PYTHONHASHSEED=280173 python3 -B bench.py --json > local.json
python3 -B bench.py --report results-313.json
python3 -B bench.py --report results-315.json
```

The [3.13 run](results-313.json) and [3.15 run](results-315.json) include all 17 cases. The report prints median milliseconds followed by median callback counts. Medians are computed separately. A count midway between two integers need never occur in any trial. Use `--cycles 1` for one six-round rotation, `--quick` for seven cases and one rotation, or `--no-memory` to skip allocation checks. Both scripts accept `--seed`.

## What is compared

The [runners](runners.py) implement a direct comprehension, a direct `list(map(...))` with a truncation check, a fresh one-pass dictionary, the public [AdaptiveMap](../../speedups/adaptive.py), and unchanged [E](../universal/E/candidate.py) and [F](../universal/F/candidate.py). The selector in the measurements is from version 0.8.0, revision `3ec86bd8c14bffeabeceb293ae11a69f073ad74f`, unchanged from 0.7. The JSON records source digests for E and F.

Each method starts empty on a fresh list. A key, if supplied, is stable and total. Equal or identical dictionary keys guarantee interchangeable immutable answers. A timer covers the complete call, including selector setup, optional key work, result creation and call accounting. Generation and validation are outside. After two warmups each six-round rotation assigns each method once to each position and each ordered pair once to adjacent positions within rounds. Two rotations give 12 timed samples per method and case. Case order is fixed. The same machine ran both interpreters.

The [checks](check.py) use the [independent contract audit](../universal/S/README.md) and independently observe calls on each workload. They check output order, first representatives, counts, balanced rotations, matching multisets and collision sizes. See [recorded traces](checks-313.json). Timed calls use the original functions without instrumentation. Their returned counts are checked against the number of distinct keys and the input length. Timing and instrumentation can change route decisions.

After timing, a separate `tracemalloc` pass reports peak traced bytes and its own call count. This includes the result list and excludes input generation. Tracing can change the policy's route. The peak measures traced allocations during a single call, with no claim about resident memory or lifetime across calls.

## Workloads

[workloads.py](workloads.py) has two positive controls using integer square roots, a 257-item period and a 16-key field projection. A shuffled version preserves the first multiset. A cheap unique case uses `abs`. Four cases adapt [map-limits](../map-limits/REPORT.md), testing hidden repeats, their shuffled tail, very wide integer hashes and an expensive unseen tail. A projection test computes the integer square root of a row sum and uses its sorted tuple as the key, valid under permutations but costly for long rows.

The remaining cases use exact integer keys. CPython reduces a positive integer's hash modulo `sys.hash_info.modulus`. Distinct keys separated by multiples of that modulus can share a hash. Equal hashes alone never justify reuse. The tests include all-colliding keys, one-third collisions at three sizes, and a paired set of 384 runs of width 12. The callback for the runs computes roots up to 4,096 bits and immediately returns `None` above that limit.

The original design had 15 cases. A seven-case smoke test motivated two additional cases, `isolated_plain` and `isolated_third`. They keep the same 16 expensive starting items but replace runs with 1,536 distinct wide integers. Their bit lengths, order of callback outcomes and number of distinct keys agree. Only the latter has a group of 512 keys sharing a hash. These targeted tests establish possible costs and give no estimate of their frequency in ordinary applications.

## Could a guard prevent these slowdowns?

A [follow-up on T](FOLLOWUP.md) found smaller costs on these known stresses, then broke the guard with same-width records differing in evaluation cost. The fastest direct loop took 0.026 ms. T took 3.605 ms when the expensive call was first and 0.027 ms when it was last. See the [raw observations](followup.json) and [script](followup.py).
