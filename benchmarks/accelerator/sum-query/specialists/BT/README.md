# Dispatch margins without enumerating assignments

The specialist assumes the fixed tables and fields in the delivery query. Windows use field 3 as their cutoff. Batches hold the packer ID, packing time, carton count and fragile count. Checkers hold their ID and three time charges. All rows can arrive in any order.

For one batch, the eligible windows and checkers are independent. Sort cutoffs and accumulate sums from the latest backwards. A lower bound search includes every cutoff equal to the packing time. Subtract that time once per qualifying window to obtain total slack. Reuse this count and slack for equal packing times within the call.

Subtract each worker’s count and three charge sums from the roster totals. This excludes every copy of the packer ID. Multiply total slack by the eligible checker count and subtract the combined check time times the window count.

For W windows, C checkers, B batches and D distinct qualifying packing times, expected work is O(W log W + C + B + D log W). Storage is O(W + C + D). A single batch needs only two scans.
