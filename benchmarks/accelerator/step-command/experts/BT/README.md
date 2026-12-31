# Metering two repeating light fades

Each bank has two ramps. Their rates sum to zero over a period because the two legs cover equal power changes in opposite directions. Rotating the sequence preserves this property. The supplied starting rates also return after the final cue, so only the meter changes across complete periods.

The specialist plays the partial period first, updating each rate before charging the new power level. These four lamp settings are the final settings. When whole periods are needed, it finishes the same cycle using combined power and rate. The last matrix row supplies their combined rate adjustment scaled by 250 milliseconds. Multiplying the cycle energy by the full period count and adding the partial energy gives exact millijoules.

The ramp lengths sum to at most ten, so their product is at most 25. Peak powers are 210 and 165 watts. The meter uses arbitrary precision when that bound risks signed overflow. Work visits at most ten cues. Other starting rates could cause drift and invalidate the shortcut.
