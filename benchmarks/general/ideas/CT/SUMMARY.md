# Reusing a cached answer across integer threshold changes

Suppose the first line of a paragraph occupies 312 pixels. Adding the next word would bring the total to 347. A greedy formatter makes the same first break at every integer width from 312 through 346. Each later line adds constraints. Intersect them and a single layout pass can certify the page count at widths the formatter has never seen.

## Learning the safe range

To learn a range, the wrapper in `experiment.py` runs the function with a recording object for each changing integer. Each interval starts unbounded. Testing whether width is below 347 makes 347 an exclusive upper bound on success or an inclusive lower bound on failure. Equality needs at most two such tests. The wrapper keeps only the tightest bounds.

Together the intervals form a box. All points inside give the same first comparison result, which fixes the next comparison and its threshold. By induction, each point follows the same path and yields the same answer.

Different paths can yield the same integer. Suppose a width outside the box gives the same page count. If the width intervals touch, the wrapper can take their union while retaining only the overlap in height. Every point in the resulting rectangle belongs to at least one of the two boxes. Taking the full bounding rectangle could include untested combinations. The wrapper keeps the new box alone if the join would exclude the new input.

## Contract and costs

Use a deterministic function that terminates and takes a fixed number of built-in integers. It may observe each changing value only through explicit comparisons against ordinary integers. Thresholds may depend on fixed data and earlier decisions. Do not perform arithmetic on parameters, compare them to one another or return them. Calls must be sequential, without reentry or observable side effects. Results must be immutable and safe to share. Rebuild the wrapper when fixed data changes.

There is no training pass. The first call runs in full. For d parameters the cache holds one answer and 2d endpoints. If all d interval checks pass, the wrapper returns the answer without calling the function. Recording adds one or two bound updates per comparison and linear work in d to build or join boxes. Only equal built-in integer answers qualify for joining. A hit resets the miss count. On the fourth consecutive miss the wrapper clears the cache and runs that call and the next 16 directly. This limits recording during churn but can miss a return to stable inputs.

## What the checks showed

Across 960 page size requests, direct layout made 266,864 comparisons against the dimensions. A dictionary caching each distinct size required 133,432. The wrapper served 881 requests from its box and made 22,160 application comparisons. It also recorded 22,160 bound updates, tested 1,868 intervals and completed 62 of 66 attempted joins. All replies matched direct execution in the original order.

In a search for the fewest legs through a network, all 130 edge cost limits were distinct. Joining allowed 59 hits. Disabling joins with the same pause policy gave zero. Alternating two keys in 256 binary searches defeated the cache. The wrapper and direct search each made 2,048 application comparisons. Exact memoization needed 16. Reuse pays only if the skipped work covers dispatch, recording, allocation and maintenance.

## When the price changes

The batch programs in `trial.py` use a related certificate. Each feasible plan has a fixed base cost plus an integer unit count times a fee. The fee applies to each leg of a route, each inspection site needed to cover every edge of a tree, or each accepted booking in a schedule without overlaps. Ties favor fewer units. As fees rise, the optimal count cannot increase. When two endpoint counts differ by one, the crossing of their cost lines settles every fee between them. The adverse case uses disjoint bookings with rewards between successive fees to force frequent changes.
