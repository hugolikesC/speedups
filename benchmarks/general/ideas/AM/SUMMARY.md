# Choosing when to build an index with room for one version

A service can sum an interval of an integer signal by reading each sample or subtracting two entries in a prefix sum table. The wider the interval, the more reads the table saves. Building a table for another signal means giving up the current one. The service must answer each request before it sees the next.

## Charging for construction

Count one operation for each source or index slot read, written or released. For 33 samples, a prefix table costs 33 reads, 34 writes and 34 releases. Its lifetime cost is 101 units. For a series of three-sample queries, each lookup saves one unit. Starting empty, the policy builds on query 101 and uses the table immediately. Stopping there costs 403 units against 303 for direct scans in the checked example. The first 100 scans are sunk costs. Only queries served by the index can repay its construction.

## One signed balance

Start with no index and a zero balance. Store two integer version IDs and one signed integer. Compute the saving for the current request by subtracting indexed cost from direct cost. If the saving is zero or negative, scan directly. If the index already covers the request and saves work, use it. Both actions leave the balance alone.

On a miss, first use the saving to bring any negative balance closer to zero. Give the rest to the requesting version. Only one candidate can hold positive credit. A rival must cancel that credit unit for unit before accumulating its own. Until the candidate reaches its build cost, answer directly.

At the threshold, discard the resident index, build the candidate and use it for this request. Set the balance to the negative of its build cost. This protects a costly index against sporadic requests for cheap alternatives. Each decision needs a cost estimate, at most two ID comparisons and a constant amount of arithmetic with machine integers.

## What the bound covers

Each ID must cheaply identify one immutable version. Both paths must produce identical answers in order without observable side effects. Assume a fixed positive integer build cost per version including disposal. Both query costs must be exact nonnegative integers known before service.

For each request, subtract the smaller query cost from both alternatives. The remaining direct cost is the saving if positive and zero otherwise. A useful index hit has no remaining cost. Each purchase consumes at least its price in fresh savings since the last purchase. All purchases together therefore cost at most the excess work of always scanning. Including direct calls gives a cumulative bound of twice that excess, excluding policy bookkeeping.

## Observations from changing demand

In `experiment.py`, each application processes 320 queries in five groups of 64. Requests focus on one version, visit distinct versions, focus on a second version, visit more distinct versions and return to the first. All ordered answers matched direct computation. Each application built three indexes.

Interval sums used 21,458 slot operations against 38,776 direct. A histogram for counting arrivals by route used 27,447 against 51,296. A binary lifting table for following graph successors used 26,611 against 48,336. These counts include setup and disposal of indexes. They omit allocation details, arithmetic and decision overhead. Physical memory traffic can differ substantially.

## Transfer and limits

Three programs in `trial.py` total energy over meter intervals, test for recent log events using last occurrence positions and follow workflow transitions using jump tables grown on demand. A competing policy builds on first reuse and retains every such index. The adverse case alternates matching intervals on two meters.

Equal alternating demand can cancel indefinitely. Protection can delay a switch after demand changes. Early search exits and partial index construction make prices uncertain, so the accounting guarantee need not describe actual work.
