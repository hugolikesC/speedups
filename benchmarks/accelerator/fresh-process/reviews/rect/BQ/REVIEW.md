# Two short reviews separated by a long gap

I found no correctness defect by inspection in `native/rect/R/candidate.rs`. Stable sorting puts boundaries before equal keys, so each snapshot counts strictly smaller keys. Subtracting the lower snapshot from the upper implements the half-open band. Positions between consecutive cuts belong to identical sets of windows. The Fenwick tree combines their counts and signed sums. Its two prefix walks can stop where their remaining contributions cancel.

At n = 4,096, `worst.py` models the opening and closing minutes of a shift sampled once per second. Each review has 512 distinct four-minute windows advancing one second at a time. All use the same latency band. R tests scan volume before checking for a shared band. The 1,024 windows require 245,760 row visits, below eight times the enclosing 32,768 rows. R scans directly.

For verified nondecreasing starts and one band, merge overlapping windows and apply the same threshold to their combined length. Each review covers just 240 + 511 rows. Separate prefix tables need 1,502 row visits, 1,504 prefix entries and 2,048 endpoint reads, plus request checks. The Python check compared these prefixes with direct selection without executing Rust. A heavily reused region could still trigger unnecessary prefix writes for many isolated windows elsewhere.
