# Predicting repeats in a two-stage map

Suppose a product code uses its last two digits for a variant. Removing those digits gives a shelf number. Formatting that number gives the display label. Codes 2413 and 2478 both produce `Shelf 24`, so the second code can reuse the formatting step. Another occurrence of 2413 can reuse the complete result.

## Two places to check

Each stage first tries a previous position at a predicted distance. The distance starts at one for consecutive repeats. After a miss, a direct-mapped table uses the low bits of the hash to suggest another position. A verified match supplies a new distance. For example, a recurring sequence of five shelves can teach the formatting stage to look back five places. A failed prediction can trigger fresh calculation.

The first stage refers directly to prior inputs and completed outputs. The second stage has its own circular history because a first-stage hit skips preparation. Consecutive hits at distance one need no new history entry. Overwriting a slot can leave a stale hint. Every probe requires the same exact eligible type and an equal value. Only plain integers, strings and bytes qualify. Other values pass through their stage directly. No lookup examines the final result.

Once per job, a successful input prediction can trigger a check for a periodic remainder. The check verifies a single eligible type in bounded blocks before comparing shifted slices. If each item equals the one a period earlier, the already completed answers supply every full copy and any trailing partial copy.

## Costs and limits

Each table has at most 4096 slots. The job also needs its ordered answers and temporary space to assemble the result. Short or mostly distinct jobs pay for checks and tables with few callbacks saved. Collisions, changing periods and long cycles can defeat predictions. A failed remainder check can scan much of the input. All reuse stays within the call. Each fresh preparation is resolved before the next one begins. Callback errors propagate, with StopIteration converted to RuntimeError.
