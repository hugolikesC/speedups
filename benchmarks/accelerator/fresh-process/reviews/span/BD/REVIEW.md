# CJ and expanding lookback windows

I found no correctness defect by inspection of `native/span/CJ/candidate.rs`. I did not run Rust. Empty spans return the specified identity. Peeling odd boundaries isolates single values, including an unpaired final value. Removing exposed nodes leaves complete sibling pairs for the next level. Each requested value contributes once, and order is immaterial. Absolute sums cannot exceed 2^48. Broad, unrelated windows can reuse summaries in logarithmic query work.

At n = 4,096 the display requests the last 1 through 1,024 readings from 32,768 values. These distinct windows total 524,800 visits, above the 155,648 direct scan threshold in `native/planner.rs`.

CJ builds 16,384 pair summaries and 16,383 internal nodes. With this power-of-two leaf count the right edge stays aligned. Each level takes a left node exactly when the remaining node count is odd. A suffix of p complete pairs therefore uses one node per set bit of p. Halving each width and rounding down gives 4,609 further merges across all windows, plus 512 single readings at odd starts.

Check for a common right endpoint and nonincreasing starts. Scan backward, extending one summary and emitting it in request order. Here that takes 1,024 readings and 1,023 merges. A final request with a different endpoint can waste the entire preliminary check before tree construction.
