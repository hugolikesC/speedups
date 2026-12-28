# Low and high readings on a USB power meter

A plug-in meter shows the lowest and highest power readings since someone last
pressed clear. A capture may start with an existing display. The task is to
recover the display at the end of each capture, in input order.

## Readings and states

Each byte from 0 through 19 records a whole-watt reading. Byte 20 means 20 W
or more. Byte 21 records the clear button. It blanks the display, so an actual
reading of zero is distinguishable from having no readings.

State 0 is blank. Each pair of displayed values `low <= high` has state number
`1 + high * (high + 1) // 2 + low`. This gives 231 pairs and one blank state.
For example, starting blank, the events `14, 21, 5, 3, 4` discard the first
reading and leave a range of 3 to 5 W, state 19. A final clear alone would
leave state 0.

## Captures and calculation

`cases(seed)` generates 120 independent synthetic captures. Each has 280 to
400 one-second samples. The load can switch levels about once a minute, with
occasional one-watt fluctuations clipped to the display range. About two
thirds of captures inherit a range around the starting load. Before each
sample there is a one in 720 chance of pressing clear.

`special(label, table, histories)` finds the last clear in each byte string.
All states become blank at that event. With no clear it keeps the supplied
initial state. It replays up to eight remaining samples directly. For longer
tails it searches the small alphabet from both ends using byte membership.
Adding the smallest and largest remaining readings to the display covers
every intermediate reading, so two table transitions suffice, even if the
extremes are equal.

This relies on the meter's specific range update and clear rule. It cannot
recover the order or frequency of readings. Each capture requires a reverse
search, a possible copy of the surviving suffix and at most 21 membership
searches. Worst-case work is linear in capture length for this alphabet.

## Check

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare with
chronological replay, verify the physical meaning of all single transitions
and exercise both generated batches, empty inputs, repeated clears, every
combination of initial state and surviving extrema, and long captures.
