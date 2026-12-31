# Previewing a cart on a rectangular guideway

A cart stops at each corner and changes direction while stationary. The preview starts halfway along a straight at peak speed. One tick advances one acceleration or braking phase. A lap contains eight phases. The seed selects their durations, accelerations, turning direction, starting location and odometer reading.

The state records two floor coordinates, forward speed and cumulative travel. Coordinates and travel use half millimetres. Speed uses millimetres per tenth of a second. With duration h in tenths, starting speed v and constant acceleration a, travel is 2hv + ah². One coordinate changes by that amount with the direction sign. The odometer always adds it, and speed changes by ah.

Paired phases restore speed each lap. Opposite straights cancel displacement. The odometer grows linearly, as does its sensitivity to initial speed. The model omits slip, corner dwell and mechanical limits.
