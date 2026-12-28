# Backlight state after a sensor log

A portable display smooths its ambient light readings before changing the
backlight. An obstruction detector can hold the current brightness while
the sensor is covered. The sensor still reports samples during a hold.
Each log starts from its own saved state and returns one final state.

The low seven bits store brightness from 0 to 127. The high bit marks a
hold. Events 0 through 127 are calibrated brightness targets. In automatic
mode each sample replaces the level with the integer floor of the average
of the level and target. During a hold, samples have no effect. Event 128
sets the hold bit and 129 clears it. Neither changes the level. Repeated
controls are valid and no event resets the whole state.

For example, starting at 40, the events 80, 128, 0, 129, 21 give levels
60, 60, 60, 60, 40. The stored state during the hold is 188. The final
state is 40 because smoothing has resumed.

## Synthetic logs

Each seed produces 32 logs of 1536 to 2303 samples plus occasional control
events. Ambient light drifts in steps of up to three toward a destination
redrawn with probability 1 in 160 per sample. The generator adds jitter
from −2 to 2 and clips at the scale endpoints. Each log has a 1 in 16
chance of starting held. An unobstructed sample has a 1 in 384 chance
of entering a hold. Each held
sample has a 1 in 28 chance of resuming automatic mode. Otherwise covered
readings remain near zero. These are synthetic operating assumptions.

## Exact specialist

Find the last resume and the first hold following it. If there is no
resume, the active span starts at the beginning unless the log starts
held, in which case the initial state survives unchanged. For a final
active span shorter than seven samples, replay through its end.

After seven active samples the level is the floor of (x + W) / 128,
where x is the entering level and W sums the seven targets with weights
1, 2, 4, 8, 16, 32 and 64 in chronological order. Repeated division by
two gives this identity even with rounding at every step. Since x lies
between 0 and 127, it can add at most one to the integer quotient of W.
It adds one exactly when x reaches 128 minus the remainder of W.

Trace this threshold backward through earlier active samples. For a
target t, reaching level k requires a previous level of at least 2k − t.
A threshold outside 1 through 127 settles the comparison. If the threshold
remains unresolved at the start of the span, replay the preceding events
from the saved state. Repeated targets can keep two adjacent levels distinct
indefinitely, so a fixed number of recent samples alone is insufficient.

The method relies on this table's averaging and control rules. Byte
searches, backward traversal and replay can take linear work per log.
Extra working storage is constant apart from the returned tuple.
Run `python3 -B check.py` here with Python 3.10 or later.
