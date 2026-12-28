# Automatic display brightness smoothing

A display restores its brightness from an initial setting and a history of
ambient light readings. Each reading has already been converted to a target
brightness from 0 to 255. The controller averages the previous setting and
the new target, rounding down. A setting of 40 followed by targets 100 and
130 gives 70 and then 100. Each history is independent. The output tuple
contains the final settings in input order.

## Input

The transition table has one row per target and one column per current
setting. No target maps every starting setting to the same successor.
Each seed generates 16 synthetic sessions of 3,600 to 7,200 samples at
one reading per second. Changes in lighting take 1 to 20 readings, followed
by 45 to 300 readings under steady light. During each steady period the
target is constant or varies by up to three levels, clipped to the display
range. Sessions end at their chosen length even partway through a change.

## Exact calculation

The specialist replays short histories directly. For the final eight
targets, multiply the oldest by 1, the next by 2 and so on up to 128 for
the newest. Call their sum W. If s is the setting before these eight
updates, the final setting is the integer quotient of s + W by 256.
This follows by combining the successive integer divisions by two.

Since s ranges from 0 to 255, it can add at most one to the quotient of
W alone. It adds one exactly when s reaches the cutoff 256 minus the
remainder of W divided by 256. Moving backward past a target x changes
a cutoff t to 2t − x. A cutoff at most zero always passes, and one above
255 always fails. If neither occurs, compare the final cutoff with the
initial setting. A target equal to the cutoff leaves it unchanged, so
the implementation can skip matching blocks of 64 such targets.

The calculation uses constant extra space per history. It depends on the
exact averaging and rounding rule. Eight zero targets erase any starting
difference, but repeated targets of 100 leave both 99 and 100 unchanged.
The worst case still requires linear work.

Run `python3 -B check.py` with Python 3.10 or later. Checks include both
seeds, chronological replay, all single transitions, empty histories and
batches, maximum-length inputs and retained answers.
