# Jumping through repeated lighting cues

Each bank has power in watts and a rate in watts per tick. A cue changes
the rate before advancing power. The shared meter adds 250 millijoules per
watt of updated power each tick.

Write the horizon as T = qP + r for period P. Without cues, initial power W
and rate R give final power W + TR and twice the sum of sampled powers
2TW + T(T+1)R. The solver adds cue effects to these ramps.

Each bank's changes telescope to zero over a period. A change d at zero-based
position i affects k = P − i samples, adding kd to closing power and
k(k+1)d to twice the sum. The combined power shift persists after that
period. The q periods have r, r+P, through r+(q−1)P later samples in reverse
order. Including this carry gives weight qk(T+r+1−i) on d.

The final prefix uses the same within-period rule and alone changes final
rates. This permits arbitrary starting values with one scan of at most P
cues and constant auxiliary storage.
