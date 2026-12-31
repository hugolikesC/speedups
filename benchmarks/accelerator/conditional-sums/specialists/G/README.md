# Exact energy for a rehearsal monitor

The solver assumes the studio’s linear opening, with peak gain equal to rate times rise duration. Both cue quadratics are monic with integer roots. Talkback includes both roots, so its length is the integer square root of the discriminant plus one. Muting excludes both roots, giving the root distance minus one. The linear coefficients locate the intervals without rounding.

Talkback starts no later than the mute. Subtract the muted portion from talkback, charge all unmuted ticks at four times the base energy and subtract three shares for audible talkback.

If both cues follow the opening, one sum of squares handles the fade and simple durations cover the plateau. Otherwise the solver replaces each endpoint with the accumulated base energy before it. This preserves interval order and measures overlaps in energy units. The operation count stays bounded as duration grows. Larger integers can still cost more.
