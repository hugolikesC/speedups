# Which optimizations help across applications?

Test up to 99 independently assigned software ideas. Eleven themes span reuse, exact validation, run skipping, coalescing, demand-driven evaluation, index construction, caches, representation, ordering, certificates and immutable results. Each theme receives nine distinct stress conditions, from short scripts through abrupt changes in workload. The authors developed and challenged their ideas before writing this comparison. No claim of prior-art novelty is tested.

## Selection risk

Each author supplies three different ordinary applications of one mechanism, a deliberate adverse workload, the direct implementation, a strong alternative and the proposed optimization. This is **author-designed evidence**. New seeds check the implementation on different inputs but do not make the programs independent validation. The original assignments included seeds 1 and 2 for local checks. Use unseen seeds 361091 and 724763 for this screen. Fix every implementation before measuring. Include every failure in a public register. Never replace an adverse case with an easier case because of a loss.

## Cost boundary

All three methods must return identical complete outputs in the same order. Preserve exact built-in types. Verify the full content of each immutable input after each call and each saved output after all methods have finished. Keep input preparation outside the clock. Charge construction, detection of reusable work, cache and index maintenance, producing all replies, and releasing temporary state. Do not charge experiment-only correctness checks or optional work counters. Disallow retained state between invocations.

Give all three methods an unscored pass. Measure each of the six orders of the three methods in a reproducible shuffled order. This balances position and immediate predecessor. Use one complete call per measurement. Keep a reply alive until the clock stops. Very short calls are susceptible to noise. Run GIL-enabled CPython 3.13 and 3.15 on one arm64 Mac, with PYTHONHASHSEED=280173. Report medians in microseconds, raw nanoseconds, matched outputs and input identities. No thresholds depend on which method ran first.

## What qualifies as a lead

The main comparison uses the **faster** median of Direct and Strong separately for each program and seed. Divide that time by Optimized on the same input. Also report both comparisons individually. Use the geometric mean over the six ordinary streams on each interpreter. Keep the two adverse streams separate and show both losses and wins. For a major lead require all of the following on both interpreters.

* At least a 2× geometric mean over the faster reference on ordinary streams.
* Every ordinary stream beats the faster reference.
* The worst adverse ratio is at least 0.5× and the median of the six ordinary faster-reference times is at least 50 microseconds.

Show all qualifying leads and also rank by the smaller of the two ordinary geometric means so a very favorable runtime cannot dominate. A result that misses these thresholds can still be useful in a specific application. A qualifying lead needs an independent baseline review and new applications before a practical recommendation. With this many comparisons isolated peaks are particularly weak evidence. No outcome here can establish that an algorithm speeds up every program.
