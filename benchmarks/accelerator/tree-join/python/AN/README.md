# Counting weighted tree joins by equal runs

Process tables from children to parents. Each subtree reports a count and a weight sum per matching key. For a fixed parent row, child choices are independent, so their counts multiply. By distributivity, the parent weight times all child sums equals the sum of all matching products. Add contributions across rows, including duplicates. A positive count keeps a label even when weights cancel.

Branches using the same column combine by intersecting their keys. A branch keyed by the output label can multiply the accumulated result once per label.

A short sample looks for long runs of equal output and join keys. Within a run, one set of branch lookups covers every row. The general path handles changing keys row by row. Both paths merge recurring labels exactly, even when the sample misses changes. Temporary weight lists cost space on long runs. The final sort can reuse existing label order.
