# Mirrored moving lights for a theater chase

Two fixtures follow a four-cue sweep. The desk stores the left fixture's pan, their shared tilt, two motion rates and separate shutter timers. The right fixture mirrors the pan. Angles use millidegrees, rates use millidegrees per frame and timers count milliseconds. Each frame lasts 40 milliseconds.

One tick plays one cue. The lights move at the incoming rates for the cue duration, then reverse either pan or tilt for the next leg. The left shutter opens first, the right opens second, both open third and both close for the return.

Opposite legs last equally long and have opposite rates. After four cues the angles and rates return exactly. Only shutter time accumulates, by at most 960 milliseconds per tick. Motion coefficients stay bounded and timer offsets grow linearly. This preview tracks cue endpoints and omits motor acceleration, shutter lag and optical effects.
