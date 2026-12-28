# Desktop power meter carry across sample batches

A plug-in display accumulates desktop energy use in tenths of a watt-hour.
When processing a batch of buffered readings, it needs the fractional
carry to begin the next batch. Each history supplies its own starting
carry. The required answer is the final carry for each history in order.
Whole display increments are outside this task.

## Register model

Each byte gives the average power in whole watts for a two-second
interval. One watt contributes two joules. One display increment is
360 joules, so the register holds 0 through 179 units of two joules each.
For a reading of w watts, add w to the register and take the remainder
modulo 180. All 256 byte values are valid. Zero watts leaves the carry
unchanged.

For example, starting at 178, readings of 4, 9, 0 and 6 give successive
states of 2, 11, 11 and 17. The same readings starting at zero end at 19.
Each transition permutes the states. The difference between two starts
modulo 180 survives any common sequence, even across display increments.

## Inputs and manual calculation

Each seed produces 24 independent histories lasting 60 to 120 minutes
each. A local generator samples periods of standby, idle, interactive
and sustained loads. The nominal reading stays fixed for one to ten
minutes with bounded sample jitter. The last period can be shorter.
The table is identical for both seeds.

The manual implementation sums the raw bytes with the initial carry
and takes one remainder per history. Modular addition makes this
equivalent to chronological replay. It reads every sample, keeps
constant working storage per history and returns an ordered tuple.
It relies on uniform sample duration, the watt encoding and the additive
table. Variable intervals, intermediate readings or state-dependent
corrections would require a different calculation.

Run `python3 -B check.py` here with Python 3.10 or newer. The check
compares the calculation with direct table replay for both seeds,
all single transitions, empty inputs and boundary cases.
