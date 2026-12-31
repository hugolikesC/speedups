# Block summaries for half-open ranges

Each distinct request gets one answer. Windows shorter than 32 values
use direct scans. The solver indexes the remaining windows only if their
combined lengths exceed twice their enclosing span.

Split that span into aligned blocks. Subtract two prefix sums to total
the whole blocks inside a request. Each sparse table level doubles the
number of blocks summarized at each starting point. Take the widest
run that fits from each end. Together the runs cover the interior.
Overlap is safe because repeating a value cannot change either extreme.
Scan the two leftover tails together and combine the results.

Sparse requests favor wider blocks. The solver caps each table's entry
count at the span plus twice the number of distinct long requests.
Setup can still waste work across gaps between distant clusters.
A final lookup restores repeats in request order.
