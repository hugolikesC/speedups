# Seasonal ride wear reserve

This solver assumes the supplied ride timetable’s regular, load and peak thresholds occur in that order. Seasons shorter than three days have zero demand throughout.

For longer seasons let `s = n - 1`. Demand equals `s² - (s - 2x)²`. Increase each strict threshold by one to obtain an inclusive minimum `T`. A day qualifies exactly when `|s - 2x| ≤ isqrt(s² - T)`. Calling that limit `w`, the interval is `[a, n - a)` with `a = (n - w) // 2`. Three integer square roots cover every season length.

Start with quiet cycles at the base price. Add extra regular cycles, the load surcharge on regular cycles, then extra peak cycles at the loaded price. The opening credit ends by midseason rounded up, so only the first crossing of each cycle threshold matters.

Checks use direct sums for short seasons, independent bisection through 10¹⁵ days and hand-counted ties.
