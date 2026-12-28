# Caching rejection decisions across branch boundaries

A pointer can cross a large empty area of a drawing without visiting the same pixel twice. When a hit test finds no object, its comparisons can also show where the same answer holds. Saving that region lets a later request skip the search even if its coordinates and identifier have changed.

## What a comparison proves

The decision routine must be pure, deterministic and terminating. Its only way to inspect either unsigned 32-bit input is to ask whether it is less than an integer threshold between 0 and 2³² inclusive. Fixed data and earlier test outcomes may determine the next threshold. The routine returns a bounded integer code determined by the comparison outcomes. Zero means inactive. Process requests in order and attach the current identifier to each result.

On a cache miss, run the routine with a wrapper around each coordinate. Each axis starts at its full range. A true test can lower the exclusive upper bound. A false test can raise the inclusive lower bound. These two intervals define a rectangle. Every point inside agrees on the first test, so the routine computes the same next threshold. Repeating this argument proves that every point follows the entire path and returns the same code.

Different paths can also agree. Suppose a point is inactive when y is below 3 for x below 10, or when y is below 6 for x at least 10. The two rectangles meet at x = 10. Joining them across x is safe for y below 3, where their y ranges overlap. Taking the enclosing rectangle would wrongly reject (0, 4). The same rule works with the axes exchanged.

## Cost of maintaining two entries

Start empty and probe the most recently used rectangle first. Keep only inactive results so a rare hit on an object cannot evict a broad empty region. Try to join each new rejection with a saved one. The ranges on the other axis must share an endpoint, and the join must contain the new point. This can discard valid coverage and cause extra misses. If no join fits, insert the new rectangle and evict the older entry when full.

Each entry holds four bounds and a code. Each probe needs at most four comparisons. A traced call pays for the full decision, two temporary wrappers and a bound update per threshold. After eight consecutive misses the cache bypasses the next 32 requests. Every request still needs input and output work.

## Work counts from three programs

In `experiment.py`, the baseline ran one decision per request. Canvas selection, paragraph overflow after word wrapping and freight route feasibility each used 2,048 distinct input pairs. Only 16 per program returned a nonzero code. The first pass varied one coordinate in ascending order. The second permuted it and changed the other coordinate.

All ordered answers agreed. The cache invoked the decision routine 80 times for the canvas, 119 for the paragraph and 80 for freight, against 6,144 direct calls in total. It made 8,015 rectangle probes and completed 225 joins. Permuting both passes of the same inputs produced no cache hits. Even a hit can cost more comparisons than a direct decision with one threshold.

Locality determines how often a region helps. The wrappers cannot enforce the full contract. Returning a raw coordinate or consulting changing state can invalidate a region. Clear the cache whenever the routine or its fixed data changes.

## Extending the idea to batches

In `trial.py`, an optimal plan certifies a range of tighter constraints. Tightening must only remove options and preserve the value of every surviving plan. As long as the chosen optimum remains feasible, nothing better can appear. The batch solver sorts distinct requests and restores the original order.

The tests seek the cheapest route at each shipment weight, the highest job revenue at each required turnaround and the fewest signal segments at each allowed amplitude range. An adverse stepped signal changes the optimum at every setting, leaving no interval to reuse.
