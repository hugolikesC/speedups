# Finding the endpoint of a mirrored lighting chase

Count the short and long cues separately. The first short cue uses both incoming rates. The second short uses both negated rates, so the two displacements cancel. Long cues also cancel in pairs, starting with reversed pan and positive tilt relative to the initial rates. Only an unmatched cue of each length can contribute to the final angles. Each short reverses pan after moving and each long reverses tilt after moving.

The left shutter opens on every short cue. The right opens on the first of each pair of long cues and the second of each pair of short cues. The solver adds those opening times to the starting millisecond counters.

This takes a fixed number of integer operations. It assumes the specified four-cue order, matching opposite durations, and shutter pattern. Different motion presets with other reversal rules require another calculation.
