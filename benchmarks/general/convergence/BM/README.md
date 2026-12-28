# USB power monitor watt-hour progress

A desk charger has a progress ring for the fraction of the current watt-hour
already delivered. The ring wraps each time another watt-hour is complete.
Replaying a log restores the final ring position. The whole watt-hour count
and the sequence of earlier readings are outside this display model.

## Events and state

Each sample reports the integer mean power over 15 seconds, from 0 to 100
watts. One watt over that interval contributes 15 joules, or 1/240 of a
watt-hour. A state from 0 through 239 counts these ticks. A sample adds its
byte value to the state modulo 240. Event 101 is a manual clear that sets
the ring to zero without advancing time. A zero-watt sample leaves it alone.

For example, starting at tick 237, samples of 2 and 3 watts leave the ring
at tick 2. A clear followed by three 100-watt samples leaves it at tick 60,
regardless of the earlier readings.

## Synthetic histories

Each seed produces 28 logs with independently sampled starting positions.
A log contains two or three charging sessions of 600 to 1,440 samples each.
Power rises from idle to a sustained level, tapers and returns to idle.
Active readings include up to one watt of variation, clipped to the device
range. Each session boundary independently has a one-half chance of a clear.
Sessions can therefore share a running total. The session lengths and power
profiles are illustrative.

## Manual calculation

The specialist locates the last clear in each raw byte string and sums the
remaining samples. If no clear occurred, it includes the starting position.
It takes a single remainder because successive additions modulo 240 compose
by addition. Only the complete ordered tuple of final positions is returned.

This calculation depends on the fixed sampling interval, the direct encoding
of watts and the clear being the last event code in this table. It would need
revision for variable intervals or saturation. A long session still requires
a linear scan. Slicing a suffix after a clear can copy that many bytes.

Run `python3 -B check.py` with Python 3.10 or later. The checks use direct
chronological table replay on both seeds, all single transitions, empty inputs,
consecutive clears, long histories and previously returned answers.
