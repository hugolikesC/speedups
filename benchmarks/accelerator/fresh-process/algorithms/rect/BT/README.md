# Packed prefixes for recurring keys

Repeated requests share answers. Short windows and light batches use direct
scans. Otherwise, binary search maps each bound to the number of distinct
keys below it. Adjacent keys that no request separates share a group.

One integer holds a digit per cumulative group total. Multiplying each
row's contribution by a pattern of ones updates all digits containing
its key. Only requested position boundaries need snapshots. Subtracting
two snapshots isolates the window. Subtracting two cumulative totals
then isolates the key interval.

If the span needs b bits, each digit reserves b count bits above 32 + b
weight bits. Adding 2^31 to each weight makes it an unsigned 32-bit
quantity. Neither field overflows or borrows from another. Removing the
bias per match restores the signed sum.

Above 24 groups or eight MiB of estimated digit storage, a Fenwick sweep
uses linear space. Sorting many distinct keys can dominate sparse batches.
