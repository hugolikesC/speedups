# Independent audit of race timings

Run these commands alongside `plan.json` with Python 3.10 or later. Only the standard library is needed.

```sh
python3 -B audit.py known.json
python3 -B check.py
```

Replace `known.json` with a single saved report to audit either seed. The command emits JSON on success. Invalid records give a diagnostic on standard error and a nonzero exit. It never imports the benchmark or the measured programs.

## Read the comparison

The primary result is `policies.timed.direct`. Ratios divide the control median by the scheduler median, so above one favors the scheduler. Each policy has comparisons with direct execution, the first and second isolated methods, the faster of those two, and the best of all three controls. The last two select a method separately per case in hindsight. Per-case ratios appear under `cases[].ratios`. The median and geometric mean give each case equal weight. `sum_ratio` divides the sums of medians, charging each case once. `direct_over_total` uses the direct total as numerator for every role.

In the eight published development cases, the equal-weight timed policy won twice against direct and lost six times. Its median ratio was 0.611 and its geometric mean was 1.126. The summed medians were 7.147 ms direct and 10.699 ms timed, a ratio of 0.668. It lost all eight comparisons with the faster isolated method.

The uncertainty section holds tasks fixed and draws 2,000 samples with local seed 47291. Each case resamples 14 rounds with replacement, pairing direct and timed within rounds. The central 95% ranges use nearest-rank percentiles. A second calculation draws complete seven-round cycles to preserve position balance. With only two cycles per case these are descriptive sensitivity checks. They cannot establish performance on new tasks.

## What is checked

- The scheduler digest and any supplied runner digest must match the plan. The earlier development report omits the runner field. Case names, group order, both seeded rotations, position counts, positive 64-bit integer durations and all seven medians are checked. JSON object key order is immaterial. The explicit order arrays determine positions.
- Every isolated run must reproduce its own step count. Only the winner may reach its isolated count. For isolated lengths a and b and first weight w, the fixed scheduler finishes with the first method and counts `(a, (a-1)//w)` if `a <= w*b`. Otherwise the second wins with `(w*b, b)`. Arrays in `work_totals` follow first, second order.
- For n timed advances with charge C and largest turn M, the audit requires `0 <= M <= C` and `n <= C <= n*M`. A started method also needs `C >= M+n-1`. Both weighted cross-method bounds must hold.

The audit also checks that some positive-integer charge history could produce the reported finish. Before the winner's last turn its charge can be `C-M` if the largest turn is last. With an earlier maximum it can be any integer from `max(C-M, M+n-2)` through `min(C-1, (n-1)*M)`. The scheduler merges increasing turn-start charges divided by weight, breaking ties toward the first method. Putting the loser's largest turn last gives its earliest possible final start. That start must precede the winning turn and its next start must follow it under the same tie rule.

The saved aggregates cannot identify the actual turn history, authenticate execution or verify unrecorded answers. Charges exclude overhead and can round a zero interval up to one nanosecond. The checks therefore avoid equating them with elapsed time. `check.py` tests the public example, generated 27-case reports under both seeds, malformed records and exhaustive small charge histories.
