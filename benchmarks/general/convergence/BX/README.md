# Portable display brightness

A display controller smooths ambient light readings so that the backlight responds gradually. A replay tool needs the final brightness after each independent session. It has a saved starting level and a log of incoming samples. Intermediate levels are unnecessary.

## Filter

The state is an integer brightness level from 0 through 255. The low six bits of each event hold a calibrated light reading from 0 through 63. The high two bits encode the elapsed interval in ticks minus one. Every event is a sample. There is no reset code.

Scale the reading by 255/63 and round to the nearest integer to obtain a target. For an interval of k ticks, use weight 1/2ᵏ for the previous level and the remaining weight for the target. Round the blended value once per arrival. Both rounding steps take exact halves upward. A gap models one update with the new target held for that interval.

For example, starting at 200, event 0 is a one-tick dark reading and gives 100. Event 127 then supplies a two-tick maximum reading. The next level is (100 + 3 × 255) / 4 rounded to 216.

## Inputs and answers

`cases(seed)` returns one label mapped to a transition table and 66 histories. The table has one 256-byte row per event, indexed by the previous level. The starting levels include 0, 1, 254 and 255 plus one level from each consecutive group of four between 4 and 251. Their order is shuffled.

Each history contains 512 to 2048 samples. Active polling usually takes one tick and occasionally two. Idle polling takes two to four ticks. Mode changes and changes in ambient light occur independently, with one-step sensor noise clipped at both extremes. The generator models a controller with bounded reporting gaps.

`special(label, table, histories)` returns a tuple of final integer levels in input order. Empty histories preserve the starting level. An empty batch returns an empty tuple.

## Manual method

Every event preserves order. Running a suffix from both 0 and 255 therefore bounds its result from any possible incoming level. If the bounds agree, that value is exact regardless of the prefix.

One update reduces the distance between two levels to at most half the old distance rounded up. Eight updates narrow the full range to at most one unit. The method tries the last eight samples, then the last 32 if needed. It skips a probe when tracking both bounds would require at least as many transitions as full replay. The second length is a heuristic. If neither probe proves equality, the method replays the entire history.

Rounding can preserve a difference indefinitely. Repeated one-tick dark samples leave both 0 and 1 fixed. The worst case needs full replay plus up to 80 probe transitions. Each probe copies at most 32 event bytes. Auxiliary space is constant per history. The proof depends on this table's ordered state transitions.

Run `python3 -B check.py` with Python 3.10 or later. The checks cover both seeds, every single transition, direct chronological replay, rounding ties, probe boundaries and retained answers.
