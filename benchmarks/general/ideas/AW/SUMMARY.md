# Sharing one ordered scan across requests with different limits

Suppose several clients want the first few CSV fields that fit their individual byte limits. The exporter adds two outer quotes to each ASCII field. Each embedded quote takes one extra byte when escaped. An eight-character field therefore occupies 10 to 18 bytes. A client with an 18-byte limit can take it. A client with a nine-byte limit must skip it. Counting quotes matters only for limits from 10 through 17 and only while a client with such a limit still needs fields.

## How the scan works

Each request gives an inclusive cost limit and a nonnegative quota. It asks for the first matching row IDs in source order. Clients share immutable rows and a deterministic integer cost function. Computing costs and bounds must have no observable side effects. Each interval must contain the true cost. An incorrect upper bound can silently admit an oversized field.

Group the current batch by limit. Clients asking for two and five matches at the same limit can share the first five IDs. Sort groups from highest limit to lowest, then scan rows in source order. For each row, append its ID to groups whose limits reach the upper bound. If a limit falls below the lower bound, skip every remaining group for that row. Their limits are stricter. When a limit reaches the lower bound but falls short of the upper bound, compute the exact cost once and reuse it for every remaining group.

Remove each group as soon as it fills. Stop when no group remains or the source ends. Slice each group's list to the requested sizes and return the answers in request order, preserving duplicates and empty results. Every group sees exactly the matching prefix it needs. Clients that also require the actual costs may force additional evaluations.

## Setup and maintenance

The cache starts empty. On first use, store a pair of bounds per visited row. An exact evaluation replaces the pair with two copies of the cost. Subsequent batches can reuse that information but must rebuild their groups. A change to the data or the scoring rule requires invalidating affected entries.

For D distinct limits with positive quotas, sorting takes O(D log(D + 1)) comparisons. A linked list lets each finished group leave in constant time. Every successful eligibility test appends one ID. Each visited row causes at most one failed test before the scan skips the remaining groups. The grouped scan therefore makes at most R + A tests for R visited rows and A appended IDs. Grouping also needs one pass through the requests, and copying replies takes work proportional to their total size.

## Observed tradeoffs

Three workloads in `experiment.py` each had 64 rows and three batches of 48 requests. Separate scans sharing a cache of exact costs made 64 exact calls per workload. The grouped scan with bounds made 16 for CSV export, 12 for point clouds within a radius and 29 for spelling suggestions filtered by edit distance. Both methods returned identical ordered answers. The call counts depend on which limits remain active when a row arrives.

For CSV, the grouped scan examined 259 characters in exact calls versus 3,424 with exact caching. Against the same grouped scan without bounds, it paid for 64 bound calls, 407 extra eligibility comparisons and 16 extra cache writes. Those costs must be weighed against the work avoided. A saved cursor per limit can prevent repeated scans. When every request used the same limit and found nothing, a cursor needed 64 row probes across the three batches. The grouped scan needed 192.

## Other applications

In `trial.py`, a purchasing program checks whether a mix of pack sizes can cover an order within budget. A delivery program tests travel budgets on grids where each move goes right or down. A display program selects descriptions that fit a line limit after word wrapping. Its adverse case combines short descriptions with large quotas, leaving little expensive work to avoid while groups stay active.
