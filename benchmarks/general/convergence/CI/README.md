# Portable power meter peak display

A portable meter records the load of a connected device ten times per second. Its peak marker rises immediately to a higher reading and falls by at most half a watt per sample. Replaying a recording reconstructs the marker shown at the end.

Each event is a whole-watt reading from 0 to 100. The marker uses half-watt units from 0 to 200. For reading w and previous state s, the next state is the larger of 2w and s − 1. The only event with a single successor for all states is a genuine 100 W reading. There is no separate reset command.

For example, start at state 64 and read 20, 35, 34 and 10 W. The states are 63, 70, 69 and 68. The final display shows 34 W. An empty recording keeps its initial state.

## Recordings

Each seed gives 48 independent synthetic histories of 1,024 to 2,047 samples. A device has a load ceiling of 15, 30, 45, 65 or 100 W. Constant loads last 50 to 260 ticks. Between them, 3 to 22 samples interpolate toward the next load with up to 3 W of variation, clipped to the device range. A recording can end during either phase.

## Manual calculation

After n ticks, the initial marker contributes its starting value minus n. A reading w from d ticks before the end contributes 2w − d. The largest contribution is the final state because each tick reduces every prior contribution equally before incorporating the new reading.

The specialist starts with the initial contribution and the newest reading. It excludes ages at which even a 100 W sample cannot improve that answer. Within the remaining window it locates the most recent occurrence of the highest reading. That occurrence dominates everything earlier in the window. Everything later in the window is at least one watt lower, so the age bound can tighten again.

At most 199 older samples enter the first search. Maximum and reverse searches may revisit bytes, especially on descending ramps. Each successive window has a strictly lower maximum, and temporary slices contain at most 199 bytes. The calculation depends on the fixed linear decay and exact units of this table. It returns one integer per recording in input order.

Run `python3 -B check.py` on Python 3.10 or later to compare against chronological table replay on both seeds, all single transitions, empty recordings and boundary cases.
