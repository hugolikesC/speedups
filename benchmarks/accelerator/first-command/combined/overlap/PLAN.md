# Skip duplicate work on a first packet

One useful property of all six operations is that exact byte-for-byte copies of a request have the same cost calculation and result. Reuse only within the current packet. After returning, retain nothing. Do not normalize spellings or assume two differently spelled formulas have equivalent meaning.

## Design before timing

First compare 24 grouping methods with a simple Go map from string to earliest position. A group table has room for 128 entries. Every entry must refer to the earliest request with identical bytes. Previously written entries in the table must be ignored. Equal lengths, shared prefixes or matching sampled bytes can only narrow the search. Check exact equality. Require all targeted cases, empty and nil entries, every count from 1 to 128 and structured randomized lists to match an exhaustive reference before ranking.

Build a pool of 128 distinct requests per [application](workloads), using the six operations cyclically. Generate a short stream of 32 or a full stream of 128 requests. Use the application's demand model, a distinct-only control and a high-repetition control of eight requests cycling in order. Use seeds 429113 and 836201 plus application index in the first and second sets respectively. The second set uses long lengths for the conditional and rounded calculations. Synthetic repetition rates do not represent observed field distributions.

Choose the lowest sum of per-packet grouping medians across the first set of 144 packets in pass one, including the map as an eligible method. Break ties by the published order. Compare with the map on the second set, including the distinct-only controls. Use eleven randomized blocks and reverse both job and method order in the second pass. Record allocation counts separately. Do not claim a saving on complete requests from the grouping ratio.

Then test the selected method including real processing, output and the required checks against an unmodified six-operation command. Keep the same per-packet limits and late error behavior. Require overall improvement on modeled demand in both passes and at most 5% additional time on distinct-only data for an in-process recommendation. For any launch claim, measure the full launch separately.
