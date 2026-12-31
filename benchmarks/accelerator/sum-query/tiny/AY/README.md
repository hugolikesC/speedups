# Scalar sums for small joins

This evaluator targets up to 4,096 possible row selections before filtering, with at most 128 rows per table. Single selections and common one-table and two-table expressions skip the general arithmetic schedule.

For other queries, a depth-first walk updates one list of selected rows. It rejects a failed comparison before visiting descendants. Each arithmetic operation runs when its last variable input becomes available. A deeper loop can reuse the result. When the final table supplies one field to a single operation, the evaluator can reuse the matching count and field sum while the parent key stays unchanged. Two fields multiplied together still come from the same physical row.

Changing keys can force repeated scans. Large joins with selective filters may benefit from indexes. Scheduling can also cost more than evaluating a few matches directly.
