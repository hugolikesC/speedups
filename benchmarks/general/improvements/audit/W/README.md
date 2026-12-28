# Future writes can disable cycle skipping

The cost of a scheduled route evaluation can depend on a key that the route never visits. In the 128-hop example below, changing the address of one final insertion and its removal raised the number of earlier route reads from 129 to 16,512. All 383 output frames were identical between the two runs. This is a count of table lookups, with no inference about elapsed time.

## A one-stop route in a changing directory

There is one job with hop limit H. Stop 0 links to itself. The first H edits each change its duration, forcing a fresh evaluation from the start. The remaining H − 1 pairs of edits insert an unrelated stop and then delete it. The live input table never has more than two entries. In one stream, the final pair reuses an earlier temporary address. In the other it uses a fresh address.

The scheduling pass tags even missing keys with their next write. The resulting table contains H − 1 keys in the reuse case and H in the fresh case. A route evaluation enables cycle detection only if the remaining hop budget strictly exceeds that table size. On one side of this boundary the first observed self-loop allows all remaining hops to be skipped. On the other side each of H + 1 evaluations reads the same edge H times. The future insertions themselves never wake the route.

| H | Tagged keys | Setup reads | Scheduled route reads | Reads with an anchor and full frame recomputation |
| --- | --- | --- | --- | --- |
| 16 | 15 | 15 | 17 | 47 |
| 16 | 16 | 16 | 272 | 47 |
| 128 | 127 | 127 | 129 | 383 |
| 128 | 128 | 128 | 16512 | 383 |

The audit calls the public function first. A separate run passes a local counting dictionary to the path helper and verifies its complete reply against the public result. Subtracting the scheduling pass's dictionary reads on a fresh copy isolates walk reads. This count excludes other dictionaries, writes, arithmetic, allocations and copying. The last column counts a separate implementation that walks once per frame, including every unrelated edit.

**Possible repair.** Choose cycle detection from the walk itself. The audit uses the doubling intervals of Brent's cycle detection. Save a station and elapsed minutes at the start of each interval of 1, 2, 4 and successively more hops. On returning to that station, the intervening edge sequence must repeat because the table is fixed during evaluation. Its hop count and elapsed minutes give the contribution of every whole lap still possible. Continue for the remainder.

This requires constant extra state for cycle detection. In a scheduled walk, every edge in a skipped lap has already been observed. Repeating those addresses cannot lower the earliest expiration or change its first occurrence. The anchor can start afresh at each resumed checkpoint. The audit tests the arithmetic independently. Integration into the scheduler would still need checks on resumption and on the cost of comparisons along short acyclic paths. The same issue arises when following a few cyclic forwarding rules in a much larger routing directory.

## An invisible layer can force an entire history of panel copies

A second experiment uses 32 rows. Each starts with the same layer of opacity 128, a row-specific layer of opacity 240 and a common layer of opacity 248. Remaining coverage falls from 255 to 127 to 7 to 0 under integer rounding. All 64 edits to the fourth layer are invisible even though none of the first three layers is individually opaque.

The final edit determines whether the implementation selects shared-overlay processing for the entire batch. Even a write of the existing front sample qualifies. The overlay's reverse index includes every occurrence of the fourth layer. Each edit to it triggers 32 suffix evaluations and creates a fresh panel, although each evaluation stops before reaching that layer.

| Final edit | Frames | Distinct panel values | Panel objects retained | Objects after pruning |
| --- | --- | --- | --- | --- |
| Remove an absent, unrelated key | 66 | 1 | 1 | 1 |
| Write the current front sample | 66 | 1 | 65 | 1 |
| Change the front gray | 66 | 2 | 66 | 2 |

The first two inputs differ only in the choice of an ineffective final write. The second retains 2080 row references inside its panel tuples compared with 32 for the first. The outer history holds 66 references in both cases. The audit counts distinct panel identities while all frames remain alive. Identity sharing is an optional saving. Correctness checks concern the full values, order and exact nested types.

**Possible repair.** Before subscription, compute each layer's minimum possible opacity over its initial state and replacements, taking absence as zero. Starting at 255, propagate a bound on remaining coverage through each row. With upper bound L and minimum opacity a, the next upper bound is `(L * (255 - a) + 127) // 255`. This is the exact residual formula for those two inputs because 255 is odd. It increases weakly with remaining coverage and decreases weakly with opacity. Induction therefore permits discarding everything after the bound reaches zero, even if different minima occur at different edits. The audit applies this transformation to each pixel payload and rechecks all replies. The extra scan may be wasted on thin layers or volatile inputs. The same reasoning can prune the tail of a capped nonnegative sum once guaranteed contributions reach its cap.

## Reproduction and scope

Run `python3 -B audit.py trial.py improved.py` with the two inspected source files as arguments. The reference rebuilds each result from the current table. It checks cart membership separately, walks routes one hop at a time and composites without an early exit. The audit enumerates all three-edit sequences over two addresses for four fixed configurations. The carts have four possible replacement states per address. Routes and both pixel layouts have five each, including deletion. Additional cases cover empty panels, very large prices, duplicate entries, exact rounding boundaries, a reroute preserving the current answer and the two experiments above.

Direct evaluation and the proposed implementation both matched the reference on 3531 payloads and 15,152 frames per method, including a second comparison of retained replies after other calls. The anchor check agreed on all 1008 route inputs. Pruning agreed on all 2007 pixel inputs and shortened at least one row on 435 of them. These finite checks cannot prove correctness on all inputs. The two stress tests isolate costs that depend on the future address set and the choice of dispatch rule.
