# Sharing a cycle index across requests of different lengths

A scanner counts overlapping matches of “aba” in a repeating block, “baababab”. It finds two matches in the first block and retains “ab” as a partial match. The next block adds two more hits and leaves the scanner in the same state. From there, multiplication accounts for any number of whole blocks. Clients starting partway through a block can use the same cycle index.

## What a jump must preserve

Each step returns a successor state, a signed integer increment and zero or more bytes. Each request gives a starting state, a nonnegative step count and an initial total. It receives the final state, updated total and all emitted bytes in order.

Requests run sequentially. The rule must be pure and depend only on the state, including the input phase. The rule cannot read the running total. An alarm triggered when that total crosses ten would need additional state. Rebuild the index when the input or rule changes.

## Finding the endpoint

To build the index, `experiment.py` evaluates every state once. Even unused states must be valid. Each state has one outgoing edge. Repeatedly removing states with no incoming edges leaves disjoint cycles. The removed edges, reversed, form trees rooted on those cycles.

For each tree node, store the distance to its root, the total increment along that path and a link to the next step that emits bytes. A request that stops inside the tree needs an ancestor at a known depth. A preorder traversal places each subtree in a contiguous interval. Binary search at the target depth finds the last node visited no later than the start. Subtract the ancestor’s path total from the starting node’s path total.

On reaching a cycle, credit the path total. Add the remaining steps to the zero-based entry position and divide by the period. The remainder identifies the endpoint. Multiply the quotient by the total increment per cycle. Add the prefix sum at the endpoint and subtract the prefix sum at entry. This takes constant control work with word-sized integers. Larger totals incur arithmetic costs that depend on their size.

Store the cycle’s bytes once with offsets for each step. After the tree emissions, append the requested slices and whole cycles in order. Each cycle can cache an immutable block of repetitions that grows geometrically up to 2,048 extra bytes. A new block leaves earlier answers intact. Producing a fresh flat result still requires writing its bytes.

## When setup pays

By default the index covers at most 4,096 states. Requests of eight or more steps count toward a threshold of eight times the state count. The request that reaches the threshold triggers construction. The cutoff is a heuristic. Setup includes unused states, graph traversal and packing emitted bytes. Only work avoided from that point onward can repay it.

The scanner demonstration applied 18 lengths, including repeats, to 16 starting states for 288 requests. A direct loop executed 246,528 steps. Caching the endpoint, gain and bytes by start and length still required 180,928 steps on 256 misses. The shared method took 48 direct steps during warm-up, then 24 setup calls and 120 graph visits. It handled 256 indexed requests and 16 empty runs. All methods agreed on the complete answers.

In another case, the last of 256 identical eight-step paths triggered construction. That cost 2,040 direct calls plus 256 setup calls. The direct loop needed 2,048 calls and memoization needed eight. These counts describe specific workloads and exclude the cost of allocation and cache lookups.

## Other applications

The programs in `trial.py` wrap report rows and score unused line space, dither grayscale strips while carrying pixel error, and rotate ticket assignments among eligible staff. Each treats one schedule round as a step and looks for cycles on demand. Short inventory forecasts from varied stock levels challenge that strategy because stock can keep drifting until the request ends.
