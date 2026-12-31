# Summing a sprite trail from four impulses

The six integers store two positions, two velocities and two sums of frame endpoints. Each axis evolves independently. Coasting for n frames adds nv to position and nx + n(n+1)v/2 to the trail, using the starting position x and velocity v.

Every starting phase gives eight impulses a, b, c, d, −a, −b, −c, −d. An impulse affecting j frames contributes j times its value to displacement and j(j+1)/2 times its value to the trail. Set H = a+b+c+d and K = 3a+2b+c. Summing those weights gives zero velocity change, displacement 4H and trail correction 4K+14H per wingbeat.

Write n = 8q+r with −4 ≤ r ≤ 3. Each completed displacement shifts every subsequent endpoint. Summing these shifts through the signed remainder gives corrections 4qH and 4qK+2q(n+r−1)H before local impulses. For negative r, undo opposite impulses in reverse order. With j backward frames remaining, the velocity, position and trail weights are 1, 1−j and (j−1)(j−2)/2.

Work uses a fixed number of integer operations. Integer sizes grow with playback length.
