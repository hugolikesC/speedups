# Tram occupancy from ticket taps

A tram operator reconstructs the last displayed passenger count for each
route segment in a batch of ticket reader logs. A tap out (byte 0)
subtracts one and a tap in (byte 1) adds one. After **each** tap the
counter stays between 0 and 192, the capacity of the car. The opening
count is an estimate, so a valid physical trip can still push the
estimate against a limit. Neither event resets the counter.

Each history supplies its own opening count and chronological bytes.
The answer is a tuple of final counts in input order. Empty histories
retain their starting values. From zero, an exit followed by an entry
ends at one. Reversing those taps ends at zero.

## Synthetic logs

Each seed selects 96 distinct opening counts, always including 0, 1, 2,
190, 191 and 192. Each log covers 512 to 1,536 taps and may end during
a stop. To model uncertainty, the generator adds an integer from −8
through 8 to the opening estimate and clips the result to obtain the
initial physical load.

At each stop the generator chooses 1 to 16 taps with probability 4/5
or 20 to 56 taps with probability 1/5. Riders leave before others enter.
The split is uniform over feasible exit counts. With p riders and v taps,
e exits require e ≤ p and leave p + v − 2e riders after boarding.
Only the opening estimate and tap bytes reach the evaluator. It accepts
arbitrary tap orders regardless of the generator's stop model.

## Evaluation

The smaller distance from the current count to either limit bounds a
block that can be processed by counting entries. Even if every tap points
the same way, the block can reach a limit only on its last tap. Twice the
entry count minus the block length gives the exact change.

When this distance is below 32, the evaluator replays up to 64 taps in
order using the supplied transition table. At a limit it first searches
for the next tap that can move the counter. The block sizes are policy
choices. The method takes linear work in the total events and histories
with bounded temporary space beyond the answers. Frequent motion near a
limit leaves less room for counting in blocks. This specialization assumes
unit changes and the stated clipping rules. It returns no intermediate
occupancy trace.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The check uses a separate event-by-event reference on both seeds, every
single transition, empty inputs, short sequences, boundary cases and
long bursts.
