# Jumping directly to a camera frame

Each axis stores position on a 1/1024 pixel grid and three forward differences. On every frame each field retains its old value and adds the old value immediately to its right. The third difference stays fixed.

Follow one unit of that third difference. To reach position it must move left three times. Each move needs a distinct frame because the assignments are simultaneous. Choosing any three frames fixes the order of those moves. In n frames there are n(n − 1)(n − 2)/6 such choices. Two moves give n(n − 1)/2 choices and one gives n. The same counts apply to every starting field with enough links to its left.

Both axes use these coefficients, including at frames zero, one and two. The formula takes a fixed number of integer operations with constant storage in integer slots. Integer widths grow logarithmically with the horizon. It accepts independent signed inputs and extrapolates past the shot without clamping.

Run `python3 -IBS -bb check.py PATH_TO_WORKLOAD` to compare literal frames and independently composed transformations.
