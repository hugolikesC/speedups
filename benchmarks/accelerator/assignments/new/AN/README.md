# Mean scroll position during a camera pan

A scene editor checks horizontal framing when showing 24 source frames
per second on a 60-field display. Each tick covers two frames. The first
position appears for two fields and the second for three. Their weighted
sum divided by the field count gives the mean visible position whenever
the count is positive. The generator allows a short stationary lead-in.

Positions use units of 1/256 pixel. Each source frame advances the scroll
by a signed distance, then changes the next advance by a fixed ramp.
The returned position starts the next frame. The model assumes a fixed
cadence and omits clipping, wraparound and easing changes.

After j frames the scroll is quadratic in j, so its accumulated total is
at most cubic. Through 10¹⁵ ticks, fewer than 2⁵³ fields contribute
position coefficients below 2¹⁰¹ in magnitude. Thus all composed
coefficients and offsets fit within 154 magnitude bits. With five initial
values below 2²⁰ in magnitude, the results stay below 2¹⁷⁷ in magnitude.
