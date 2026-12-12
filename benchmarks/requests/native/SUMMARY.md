# When checking the work costs more than doing it

Imagine a price list with two suppliers. The quoted price is £7 from either one. A customer switches to the second supplier. The result looks unchanged. If the second price rises tomorrow, which stored quotes should change? An engine that compares only yesterday's answer can return a stale price. An engine that recalculates everything spends time on unrelated changes.

The [nested query interface](../../../docs/fastqueries.md) lets a calculation read a value or ask a smaller question. It remembers which inputs each answer used. When a parent asks for a child already in memory, the parent's record must include those reads too. Otherwise a later edit to a grandchild can slip past both callers. The dependency record is rebuilt on every miss, including the price switch that leaves the answer unchanged.

## A less expensive check

The [native engine](masked/README.md) sets one bit for each input the calculation touches. A change sets the matching bit and advances the batch number. When an answer has missed just one batch, a quick intersection can rule out any relevant edit. When it has missed several, a table tells us the last batch that wrote each of its bits. This handles long gaps without storing the edit history. After 1,024 inputs several inputs can share one bit. A collision can force unnecessary work. It cannot hide a changed input.

An earlier [Python experiment](../transfer/RESULTS.md) suggested that validating the requests and every callback was more expensive than the calculation in many programs. We moved validation and cache management into C. The caller still supplies the same Python function. We also built a [second C engine](direct/README.md) that keeps its answers only while every input stays equal. Both check types, ranges, the order of questions and the maximum path length, even through a cached subtree.

## How much changed?

On CPython 3.13, 22 previously measured streams took 363.379 ms with checked Python. Allowing a caller to enforce the rules itself brought that to 120.751 ms. The simpler checked C engine took 116.375 ms. With dependency tracking it took **62.727 ms**. That is a factor of 5.79 against checked Python, 1.93 against trusted Python and 1.86 against the simpler C control. The last comparison comes closest to isolating what we gained from reuse. These implementations also use different storage and callback code.

Across 2,562 batches the simple C memo ran the calculation 484,959 times. Tracking reduced that to 219,582 while producing all 184,006 requested answers. It beat the simpler C engine in 20 of 22 streams on both interpreters. With CPython 3.15 the checked Python time fell from 309.774 to 54.951 ms. Yet every custom program beat the general engine. The 3.13 specialists took just 17.929 ms combined. They could bypass callbacks and calculate directly.

## What the numbers leave out

The [comparison](RESULTS.md) also covers 24 earlier streams and four reports over public source history. All were known before the timed runs. The native engine beat both Python package modes in all 50 streams on both versions. One margin was below one percent. These are repeated observations on one Mac. Each stream used eight measured passes after warmup. We summed per-stream medians from fresh construction through release and kept every reply. We checked values, types, order and unchanged inputs separately.

The extension was loaded before timing. A first load took as long as 228 ms here. A warm worker pays the load cost once for many related batches. The [memory probe](memory/RESULTS.md) also found a cost for spare capacity. With 8,192 possible questions, 4,096 inputs and only 32 requested roots, the tracked native table and engine retained 1.35 MB of traced allocations. The simple C engine retained 0.17 MB. Calling clear reduced the first figure to 33 KB while keeping the current input values. Measure both lifetime and active size before choosing the engine.
