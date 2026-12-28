# One day of overlapping bookings can force a full pass at every fee

A reservation costs one fee minus its reward. A batch asks for the cheapest feasible selection at each fee, breaking ties toward fewer reservations. Intervals that only touch at an endpoint are compatible. The fixed-scale method recognizes independent groups of mutually overlapping choices and otherwise builds a general scheduling solver. The change of algorithm can be significant even if all but one day have a single offer.

## A family with a different optimum at every fee

Consider m days of four time units each. On day k, numbered from 1 through m, use either a single offer worth k or three offers with the following local times and rewards. Put R = m + 1.

| Offer | Start | End | Reward |
| --- | ---: | ---: | ---: |
| Early | 0 | 2 | R |
| Middle | 1 | 3 | 2R − k |
| Late | 2 | 4 | R |

For an integer fee x from 0 through m, the early and late offers together cost 2x − 2R. The middle offer alone costs x − 2R + k. Both short offers win below k. At k the middle offer wins on count and remains preferable above k. The single-offer version also loses one reservation at k, since its fee then equals its reward. No day interferes with another.

The test requests all these fees in reverse order, then repeats three of them. With just single offers, the independent-group shortcut applies. Replacing even the final day with three offers defeats that shortcut. Each job survives compatible-prefix pruning. The middle offer improves on the early offer for the same compatible prefix. The late offer can extend the early one.

The optimal count drops by exactly one at each consecutive fee. In a slice bounded by evaluated fees, the endpoint count gap therefore equals their distance. Any nonempty interior has gap at least two and fewer unresolved prices than that gap. The support search probes either an endpoint of the unresolved slice or a consecutive integer at a crossing. It repeatedly faces the same condition in the smaller slices. Every distinct fee needs a solve, each visiting every retained job. With m + 2 jobs this takes (m + 1)(m + 2) visits.

## Separating the independent decisions

The alternative in `audit.py` first removes offers whose reward does not exceed the minimum fee. Skipping one always wins or ties on price with fewer reservations. A backward scan of end-sorted jobs cuts at any boundary where the last end on the left is at most the earliest start on the right. All choices on opposite sides are compatible. Minimum costs add across the cut. For a global cost tie each side must also be individually optimal, so the minimum counts add too.

Within each block, a prefix table keeps the best reward for each attainable reservation count. A job either gets skipped or extends a compatible prefix by one reservation. For each count the resulting quote is a line in the fee. Process counts in decreasing order, keeping a stack of winning lines and their first integer fees. A smaller count wins at equality. Pop a line if its successor takes over at or before its first fee. Combine the block switches as changes to total reward and count, then look up each fee in the sorted list of changes. This preserves the complete answer in request order.

For n jobs, Q requests and block sizes s, the local tables use at most the sum of s squared in work. Sorting and lookup add O((n + Q) log(n + 1)) work. Only one block needs its table at a time. The approach is attractive for bounded block size and many different optima. The same decomposition applies to route pricing when every path must traverse fixed checkpoints in order and adjacent segments have independent choices and additive costs.

## Work observed and a counterexample to the alternative

The test replays the booking dispatcher with a counting wrapper around the unchanged scalar solver. Each scalar call visits every retained link. A local transition is one attempt to extend a compatible table entry by one booking. The columns measure different work. They exclude group recognition, predecessor searches, row copies, sorting, hull arithmetic and materializing replies.

| 64-day input | Jobs | Scalar solves | Link visits | Largest block | Local transitions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single offers | 64 | 0 | 0 | 1 | 64 |
| Three offers on the last day | 66 | 65 | 4,290 | 3 | 67 |
| Three offers every day | 192 | 65 | 12,480 | 3 | 256 |
| Every day plus a spanning offer | 193 | 3 | 579 | 193 | 12,353 |

The spanning offer covers all days and pays 2mR − 1. At zero fee it loses by one. From fee one onward it wins, so the support calculation needs only the two endpoints and fee one. The offer connects every day into a single block. The local table grows with each additional day, doing 3m² + m + 1 transitions. A practical dispatch would keep the existing simple-group check, estimate the sum of squared block sizes before allocating tables and retain support search for large connected regions. The work counts alone do not determine a crossover.

## Verification

Run `audit.py` with the original trial module followed by the improved module. Small cases enumerate paths, installation subsets and pairwise compatible reservation subsets. Longer schedules use an independent recurrence ordered by start time with a forward search for the next compatible reservation. The checks include every incoming-edge choice from a small signed alphabet through three route vertices after the source, five independent path intercepts, all increasing-parent trees through four sites with four cost choices, and two end-tie orders of a five-interval catalogue.

Additional cases translate the entire fee domain upward by a large integer and subtract the same amount from every per-unit base cost. This leaves every possible quote unchanged. Empty batches, duplicate queries, equal endpoints, negative costs and fees around an integer wider than 127 bits exercise boundary behavior.

The two public methods matched the reference on 5,235 inputs and 42,022 quotes per method. The component alternative matched all 2,070 booking inputs. All 12,540 returned tuples were checked again after later calls, including exact integer types and ordering. These finite checks cover the constructed families and do not establish correctness for every graph, tree or schedule.
