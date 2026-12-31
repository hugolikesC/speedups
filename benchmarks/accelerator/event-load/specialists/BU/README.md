# Counting occupied bins across quiet nights

Deposits use the first 24 quarter-hour slots. The earliest pickup can move from slot 56 to slot 48. In reports covering at most 48 slots, only deposits and their exact cancellations occur. Net additions are nonnegative, so new occupancy levels already arrive in sorted order.

Longer reports group signed changes into four-week blocks. The model limits bookings to 170 slots, even with a deferred pickup. Splitting each crossing at its block boundary lets both blocks start at zero and run independently. For other inputs, an interval crossing multiple boundaries triggers a single global sweep.

Sorting distinct boundaries within a block gives constant-load spans. Subtracting all nonzero durations from the horizon recovers idle time, including untouched weeks. Dictionary operations take expected constant time. Storage grows with event count. The final sort depends on the number of distinct loads.
