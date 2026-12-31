# Easing a camera between two keyframes

A camera moves along a straight line over 16 to 48 frames. On each axis, the offset at frame t is k t²(3D − 2t), where D is the shot duration. This cubic starts and ends with zero instantaneous velocity. Positions use units of 1/1024 pixel. The integer scale k sets direction and restricts endpoint offsets to multiples of D³ grid units.

Each axis stores its position and the first three forward differences. These represent the next displacement, discrete acceleration and change in acceleration. Each frame adds the old differences simultaneously. A cubic has constant third difference, so the update introduces no rounding.

An editor stops at the second keyframe. Continuing the arithmetic extrapolates the curve without clamping. After t updates each matrix entry is zero or one of 1, t, t(t − 1)/2 and t(t − 1)(t − 2)/6. All stay below 2¹⁵⁰ through 10¹⁵ updates.

Run `python3 -IBS -bb check.py`.
