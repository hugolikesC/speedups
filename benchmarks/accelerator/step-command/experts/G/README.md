# Skipping complete camera orbits

A dolly tracks a product on a horizontal conveyor. Each of four cues changes velocity linearly over an even number of frames. The velocity marks relative to the belt are u, v, −u and −v. Opposite cues last equally long. Their relative displacements cancel because each displacement equals the duration times the average endpoint velocity.

A lap therefore restores both velocities and moves the camera only by the belt travel. Adding the first two horizontal velocity changes to twice the initial horizontal velocity gives twice the belt speed. Multiplying by the duration of the first two cues gives the horizontal displacement per lap.

The calculation plays up to three leftover cues from the original state, then adds the complete laps. This takes constant work and storage over the supported range. A bound of 360,000 micrometres per lap determines when to use arbitrary precision. The shortcut assumes the specified paired ramps and belt direction. It does not validate arbitrary schedules.
