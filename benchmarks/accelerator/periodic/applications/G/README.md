# Filming a product on a conveyor

A programmable camera dolly circles a moving product. The state records floor coordinates x and y in micrometres and the corresponding velocities in micrometres per frame. One tick plays one motion cue lasting 20 to 60 frames.

Each cue ramps velocity linearly over 2h frames. With starting velocity v and change Δv, displacement along each axis is 2hv + hΔv. The even frame count makes this an integer. The direct loop updates both positions using the incoming velocities before changing either velocity.

Relative to the conveyor, the four velocity marks are u, v, −u and −v. Opposite cues have equal durations. Over a lap the dolly advances exactly as far as the product. Velocity repeats, so positions and coefficients of repeated lap maps grow at most linearly.

This model predicts cue endpoints. It omits motor limits, rail length and camera orientation.
