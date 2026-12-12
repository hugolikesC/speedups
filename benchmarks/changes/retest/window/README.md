# Looking ahead within one edit frame

After applying an edit, suppose the caller supplies the full request list for the current frame. A cache has `K >= 1` equal slots. Every miss admits its result, evicting exactly one resident if full. Every hit and admission records recency. There is no prefetch, voluntary removal or extra dependency budget. Before the next frame, both policies invalidate every cached result affected by an edit. Repeated evaluation on the same snapshot gives the same answer and read dependencies.

**Rule.** At each full miss, choose a nonempty prefix of the residents, oldest first. Inspect a contiguous window starting at the very next request and ending no later than the frame boundary. Evict the candidate used latest for the first time in that window. An unseen candidate ranks after every visible one. Break ties toward the oldest. Both lengths may change at every decision, including adaptively. An empty window gives ordinary least recently used eviction (LRU).

**Guarantee.** Every miss occurs at a position where LRU also misses. At the end of each frame both caches have the same IDs in the same recency order.

## Why this works

Prepend the initial surviving IDs in recency order as virtual requests. Suppose a miss for `y` evicts `x`. Every resident newer than `x` has already appeared since the last `x`. Every older resident belongs to the candidate prefix and must appear strictly before the next `x` in the window, or within the window if `x` is unseen there. Otherwise that older resident would outrank `x` or win the tie.

Together with `y`, these are `K` distinct other IDs after the last `x` and before its next use or the frame end. Thus if `x` returns, LRU must also miss it. A first request for an initially absent ID is compulsory for both. If `x` never returns, it cannot belong to the final `K` most recent distinct IDs. Every final omission from the virtual history has such a last eviction. The cache sizes agree and each resident is ordered by its last touch, proving endpoint equality. Eager invalidation therefore leaves matching starts for the next frame.

The distinct-ID test is sharp. For any eviction lacking those `K` intervening IDs, LRU either hits when the evicted ID next returns or still holds it at the endpoint. The prefix and window give a sufficient local way to pass this test.

## Consequences

* Any nonnegative charge per evaluation position can only decrease or stay equal. This includes reads inside a pure callback. Fixed per-ID retirement weights within a frame work too. For each ID the eviction count equals initial presence plus misses minus final presence. Edit invalidations match between frames.
* With lookahead `h`, inspecting more than `h+1` oldest residents is unnecessary. At most `h` distinct candidates are visible. One-step lookahead therefore needs only the oldest two slots. If the next request names the oldest, evict the second-oldest when available. Otherwise use LRU.
* For this one-step rule, each departure from LRU replaces two consecutive misses with a miss and a hit. LRU evicts the oldest and then the second-oldest. The new rule retains and immediately touches the oldest, so after the pair both orders coincide again. These disjoint pairs can save at most half of LRU's misses. Starting with `ab` and requesting `ca` attains that bound.

## Limits and small counterexamples

Start with two residents `ab`, oldest first. Charge one per evaluation except for `b`, which costs `W > 1`.

* On `cab`, the one-step rule pays `W+1`. Using LRU for the first miss and one-step lookahead for the next pays just two. Both attain the minimum of two misses and finish at `ab`. The weighted gap can grow arbitrarily large, even though both beat LRU's `W+2`.
* On `cba`, looking only at the last future request skips the imminent `b`. This incorrect rule pays `W+1` against LRU's two, again with two misses each.
* On `c`, evicting the newest among unseen candidates leaves `ac` instead of `bc`. A request for `b` next frame now misses.

The guarantee excludes policy computation, varying eviction costs, extra memory, cache-hit overhead and elapsed time. A dependency link budget can force multiple evictions or refuse admission. These cases need separate reasoning.

## Unequal costs

[Choose disjoint one-step interventions](PAIRS.md) when a list and the
evaluation or retirement charges are known. The [full weighted reference](../weighted/README.md)
permits additional evictions. The [cold timing experiment](../clocks/README.md)
uses the ordinary one-step rule with no advance knowledge of charges.

## Prior work and checks

For all residents and a fixed window this is the known paging policy LRU(ℓ). Boyar, Favrholdt and Larsen define it, including the all-visible case, and prove conservativeness in [The Relative Worst-Order Ratio Applied to Paging, Lemma 11](https://www.imada.sdu.dk/~kslarsen/Papers/Resources/BFL07j/paper.pdf#page=23). Dorrigiv's proof explicitly establishes pointwise miss containment for fixed lookahead in [Alternative Measures for the Analysis of Online Algorithms, Lemma 5.1, p. 49](https://uwspace.uwaterloo.ca/bitstreams/835646f8-18c9-4f92-ac6e-64fa4c677509/download#page=60). The argument above spells out the adaptive prefix choice, finite-frame endpoint and cost accounting for this application. No novelty claim is intended.

Run `python3 -B check.py` with Python 3.10+ and its standard library. `window.simulate` accepts a fixed pair or a chooser receiving the position, current resident tuple and full request tuple. It returns zero-based miss positions, evictions and final order. `window.work` sums miss and optional retirement charges. This is a reference simulator.

The check enumerates lengths zero through five over four IDs, capacities one through three and one canonical initial order per starting size. It tries every clipped prefix and window, combining choices only when they remove the same victim. Across 12,285 frames it checks 15,499 distinct trajectories against a separate LRU reconstruction. Exactly 2,928 of those trajectories have fewer misses. This enumeration is a correctness check, with no workload frequency interpretation.
