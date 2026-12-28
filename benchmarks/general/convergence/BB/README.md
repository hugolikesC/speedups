# Backlight smoothing across wake sessions

A display controller saves its filtered brightness when the screen sleeps. A replay tool needs the final saved level for each independent session, in input order. Each one-second sample is the target brightness already chosen by the ambient light sensor, in the same 0 to 255 range as the stored level.

The controller averages the previous level and the new target, rounding halves upward. A stored level of 40 followed by targets 81 and 60 produces 61 and then 61. An empty session keeps its initial level. Every target is an ordinary reading. No single event resets the state.

## Synthetic sessions

The 72 histories mix 40 quick wakes of 0 to 12 samples, 20 sessions of 30 to 480 samples and 12 longer sessions of 3,000 to 10,200 samples. A local seeded generator shuffles the lengths. It draws initial levels from three ranges, with weights of 20% for 8 to 23, 70% for 32 to 95 and 10% for 160 to 239.

The target starts centered on the stored level two times in three. Otherwise the generator draws a new center. Each second the center has a 1 in 300 chance of being redrawn and a 10 in 300 chance of drifting one step. The difference of two independent draws from 0, 1 and 2 adds small fluctuations. Both the center and the reading stay within byte bounds.

## Exact calculation

The specialist replays sessions shorter than eight samples with the supplied transition table. For longer sessions, let x be the level just before the final eight targets. Multiply those targets in chronological order by 1, 2, 4, 8, 16, 32, 64 and 128. Add 255 to the sum to get W. The final level is the integer quotient of x + W divided by 256. Expanding the eight integer halvings gives these powers of two, and their sum accounts for the eight rounding increments.

Since x is a byte, it can increase the quotient of W by at most one. That increase occurs exactly when x reaches the threshold 256 minus the remainder of W modulo 256. To test a threshold t one sample earlier, replace it with twice t minus the intervening target minus one. This follows by solving the rounded average inequality for the previous level. A threshold at most zero is always met and one above 255 is impossible. If the test reaches the start of the history, compare with the initial level.

This calculation depends on the exact half-up averaging rule. It uses constant working space per session and can scan the entire history. Repeated targets of 73 preserve both 73 and 74 indefinitely, so discarding all but a fixed tail would be incorrect.

Run `python3 -B check.py` with Python 3.10 or later. The checks cover both seeds, all single transitions, session order, empty inputs, the eight-sample boundary and retained results.
