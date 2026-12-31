# Moving a layered backdrop

An animation editor tracks horizontal offsets for clouds, a distant ridge
and a foreground fence. Offsets use sixty-fourths of a pixel, with positive
values to the right. A rightward camera pan moves the fence left by the
full camera displacement. The ridge moves half as far and the clouds a
quarter as far. Wind adds a separate cloud drift in offset units per frame.

Pan speed uses sixteenths of a pixel per frame. Each frame first adds
the fixed ramp to the speed, then moves all three layers using that
updated speed. This order matters when the camera reverses direction.

After n frames the accumulated pan is n times the starting speed plus
n(n + 1)/2 times the ramp. All generated states and composed coefficients
stay below 2¹⁰¹ in magnitude through 10¹⁵ frames. The model omits wrapping,
clipping and changes to the ramp or wind.
