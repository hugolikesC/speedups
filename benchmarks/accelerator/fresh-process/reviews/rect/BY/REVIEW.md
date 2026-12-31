# Two clusters of rolling reports

I found no correctness defect by inspection of `native/rect/AM/candidate.rs`. Empty windows and reversed bounds retain zero answers. Stable partitions preserve window order within each bit bucket. Subtracting the two strict prefix results includes the lower cut and excludes the upper. Neither outside region can contribute, so both may share the largest code. Signed sums fit 64 bits under the study limits. The matrix shares passes across many overlapping requests with different cuts.

The example counts quarter-hour demand readings in one load band and sums forecast errors. At n = 4096, two runs of 512 distinct four-day windows cover opposite ends of 32,768 readings. Each window spans 384 readings. The gap inflates the enclosing span. AM scans because 1,024 × 384 equals its inclusive threshold of 12 × 32,768. Whole-request deduplication cannot help.

After verifying a common band and nondecreasing starts and ends, start fresh count and weight prefixes after each gap. Each run needs 384 + 511 readings. That gives 1,790 row visits against 393,216, plus request validation, prefix storage and two differences per answer. Disjoint windows save no reads and still pay for prefix writes.

Python checked the proposed prefixes against direct scans. I did not run Rust or measure elapsed time.
