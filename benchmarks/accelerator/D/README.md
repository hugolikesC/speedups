# Cycling routes and rest stops

A cycling club timetable displays durations for sections of four synthetic trails. Each has 32 legs between successive checkpoints. The route card records metres travelled, metres climbed and the number of rest units at the end of each leg. Each of four pace profiles supplies seconds per kilometre, per metre of ascent and per rest unit.

A request packs the trail, pace, first leg and last leg into a plain integer. From high to low these use 2, 2, 5 and 5 bits. All indices start at zero. Both legs are included and the first cannot exceed the last. The rider takes breaks at intermediate checkpoints only.

`score` sums distance and ascent over the selected legs and rest units over all but the final leg. It rounds the total duration up to whole seconds. `post` rounds that time up to a multiple of five minutes and returns minutes. The result of each frame preserves every request position, including duplicates. The trail data and pace rules are fixed, so both the initial fields and each change list are empty.

## Two kinds of demand

The ordinary stream combines six club boards. Each compares two paces on a mix of favourite and rotating sections. Some boards share trails and profiles. One refreshes every frame, while the quietest has a one-in-twelve chance of refreshing. A frame contains the complete current display.

The adverse stream is a regional catalogue export with a different proposal at every position. No complete request repeats across pages, although many trips still traverse the same legs. Both streams use the same calculation.

## Reusing parts of different trips

`special` builds two prefix arrays the first time it sees a trail and pace together. It records departure time after any break at the origin and arrival time before any break at the destination. Subtraction cancels everything before the trip, including the origin break. Every intervening ride and break is included exactly once.

The arrays use integer milliseconds. Each metre contributes the profile's seconds-per-kilometre number in milliseconds. Climbing and rest costs contribute whole seconds scaled by 1000. For a duration of t milliseconds, rounding up to seconds and then to five-minute slots gives the smallest integer q with `300000 * q >= t`. Thus the implementation can add 299999 once, divide by 300000 and multiply by five. The origin array stores the rounding offset minus departure time.

For example, the first two legs on trail zero cover 2500 metres and climb 30 metres. At pace zero they take 750 seconds of riding plus 150 seconds of climbing. The break at the destination is excluded. The answer is 15 minutes. Rounding each leg separately would produce 901 seconds and incorrectly reserve 20 minutes.

## Costs and transfer

Each call allocates a direct lookup table of 16384 slots for final replies. Only requested codes get values. There are at most 16 pairs of prefix arrays, each built in one pass over 32 legs. Later trips for that pair require two endpoint values regardless of length. Exact repeats need only the stored reply. All state is local to the call.

The table costs space even when every request differs. A few short trips on many trails may not justify prefix construction. The output still requires one value per position.

A general runtime could offer a range operation that groups requests by fixed parameters and stores cumulative totals on both sides of a boundary charge. Examples include freight routes with terminal fees and equipment schedules with setup time between jobs. This requires additive contributions and a known endpoint rule. A rest policy that depends on time since the last break would need additional state. Combining rounding stages also requires a proof for the particular units and rounding rules.

Run `python3 -B check.py` with Python 3.10 or later. It checks both streams on seeds 1 and 2, the hand calculation, saved replies, exact types and bounds, and the full set of 8448 valid trips against direct evaluation.
