# Bounding the cost of reordering Boolean checks

A catalog filter tests 24 requirements in order and rejects an item at the first failure. Suppose six items in every ten lack the first 23 requirements, three lack only the last, and one passes. Ranking checks by how often they reject puts the last check at the end. Yet once an item passes the first check, only the last one can reject it. Learning from failures that occur late in the scan can reveal this overlap without running every test on every item.

## Learning from the ordinary scan

Keep the first check in place. If it passes, try up to two stored checks early, subject to a budget. Call these early evaluations probes. Stop on any failure. If the probes pass, resume the original order and skip the checks already tried. When the ordinary scan finds a failure from the third check onward, put its index first if absent and retain the old first choice as the second. A probe that rejects leaves the order unchanged. Fewer than three checks use the direct scan.

The filter starts with no hints or credit. It needs no training pass or future rows. For each of the fixed checks, store the cumulative weight through that position. Setup takes linear work and space in the number of checks. Each row needs one credit update, at most two budget tests and at most one change to the remembered pair. The remaining scan compares each position with up to two skipped indices.

## Charging for a hidden failure

A successful probe can waste work. If the second check would reject after reading one item, moving an eight-item sum ahead of it can cost seven extra reads even when the sum rejects. The budget must cover that possibility.

Give each check a fixed positive integer weight. Unit weights count calls. Before each probe, require enough credit to cover eight times the total weight of all probes on this row, including this one. After the row, add a lower bound on what the original order would have spent and subtract eight times the possible excess. Cap credit at sixteen times the largest weight.

When the original stopping point is known, add its exact cumulative weight. Only the weights of passed probes beyond that point count as excess. When a probe rejects, add the first two weights since the original order had to reach the second check. Count as excess the amount by which total probe weight exceeds the second check's weight. The budget keeps credit nonnegative. Starting from zero, cumulative excess therefore cannot exceed one eighth of direct work on any completed prefix of the stream.

## Observations and limits

In `experiment.py`, the catalog example took 3,622 calls for 1,000 items against 10,200 in the original order. Both kept the same 100 items. For 1,000 points tested against a convex polygon, the guarded order made 8,892 calls against 23,550 direct. With three rotating failures competing for two slots, the guarded filter made 4,494 calls against 3,996 direct over 999 rows.

The bound covers weighted checks. Setup, scheduling and memory access can outweigh savings on cheap checks. Each check must be a pure Boolean function defined on every row. Only the conjunction may affect output. Every accepted row passes all checks once, preserving order and duplicates. Side effects, ordered error reporting and dependencies between checks invalidate this use.

## Applying the idea to edits

In `trial.py`, one known failure keeps an entire collection invalid until that part changes. A dictionary keeps only the latest unchecked value for each part. Fixing the known failure triggers checks of pending parts until another fails or all pass. Every edit still produces a readiness flag. One repair can demand a full scan.

Three programs check printable document pages, audio blocks for samples outside the signed 16-bit range, and shift rosters for double bookings. The adverse case edits each short page once before fixing the invalid page. Every replacement then needs checking and the dictionary adds work.
