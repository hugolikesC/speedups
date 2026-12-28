# Replaying carton line modes at shift handover

A factory simulation records a requested pace change and the fill band of the buffer between a carton feeder and a sealer. A handover report needs the final equipment modes for each shift in input order. This is offline replay. The recorded buffer readings stay fixed as the modes change.

## Model

Each machine has nine integer tiers, from idle at zero to the highest tier at eight. The state is nine times the feeder tier plus the sealer tier. Each 15-second event encodes two signals.

| Signal | −1 | 0 | +1 |
| --- | --- | --- | --- |
| Pace | Slow down | Hold | Speed up |
| Fill | Low | In range | High |

The code is `3*(pace+1) + (fill+1)`. Add `pace-fill` to the feeder and `pace+fill` to the sealer, clipping each result to its tier range. A high fill reading favors the sealer. Each of the nine events has multiple possible successors across the 81 states.

For example, state 21 means tiers 2 and 3. Four events of code 6 each raise the feeder by two while the sealer holds. The feeder saturates at eight. Code 1 then lowers both by one. The final tiers 7 and 2 give state 65.

## Generated shifts

`cases(seed)` generates 40 synthetic shifts of six to ten hours each, with independent initial modes. Demand varies in periods of 10 to 30 minutes. Quiet, normal and busy periods have probabilities of one quarter, one half and one quarter. In each tick their respective chances of a lower or higher pace request are 45% and 10%, 20% and 20%, or 10% and 45%. Other requests hold the pace.

The buffer starts in the middle band. Each tick has a one-in-four chance of sampling a new band with probabilities 20%, 60% and 20% for low, in range and high. Shifts end at their chosen length with no shutdown sequence.

## Manual calculation

`special` reads the two extreme states in each table row. For either tier the sum of the successors of zero and eight, minus eight, recovers its signed increment. This works because the two updates are independent clipped additions.

Scan each tier's increments backward. Track the running sum and its minimum and maximum, including zero. For a suffix whose sum is D, minimum is L and maximum is H, its effect on a starting tier x is to clip x + D to the interval from H through 8 + L, until that interval collapses.

Prepending an earlier increment shifts the sum. The old interval already lies within the old shifted tier range, so intersect it with the new shifted range. A rising sum reaching the old upper endpoint fixes the result at that endpoint. A falling sum reaching the old lower endpoint fixes it there. This also handles a two-tier move that overshoots a bound. If neither occurs, apply the remaining interval to the actual initial tier.

The two scans can stop at different events. A history of hold requests with the buffer in range requires both full scans. Each call rebuilds the increments. There are no saved summaries. The method depends on this table structure and answers only the final-state query.

Run `python3 -B check.py` using Python 3.10 or later. It compares full ordered answers against chronological replay, including all initial modes with every event sequence through length three, empty inputs, long histories and the example above. It also builds all reachable single-machine maps and checks each possible increment prepended to a representative of each map.
