# Regression check for the eight earlier operations

Use the [1.2 launch jobs](../../../first-command/expanded/RESULTS.md) and the original measured 1.2 binary, rebuilt and checked by SHA-256. Test 48 earlier single and mixed packets, 72 grids and 72 sets of paired schedules. Verify job and answer digests against the earlier records. Compare the old and new binary on identical files. Include reading, computing, writing the answer and exiting. No process survives between jobs. File pages may remain in memory.

For each group run five shuffled blocks per job, reversing job and method order for pass two. Collect all 3,840 launch times. Require correct output bytes and successful exit after every launch. Report sums of per-job medians, individual wins and the slowest ratio. Flag a slowdown exceeding 5% on either pass for investigation before release. Use a separate balanced repeat if a group crosses that limit. Retain both comparisons.
