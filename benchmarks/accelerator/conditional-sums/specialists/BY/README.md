# Blank width along a gallery wall

The two viewing circles share an integer centre h along the wall. Completing the square gives a bound on (x − h)². For the inner circle the bound is h² minus the constant coefficient. The outer test is strict, so subtract one more before taking the integer square root. This preserves exact ties even on very long walls.

The outer circle contains the inner circle. Each full interval covers twice its integer reach plus one joint. At a wall end, clip the reach separately on either side of h. Subtracting the two counts gives the number receiving only the intermediate width.

The entrance adds a separate taper. Count the door once and sum squared distances on each clipped side using k(k + 1)(2k + 1)/6. Three exact roots and fixed arithmetic give total millimetres. The method assumes the generated coefficients and nested circles. Off-centre intersections would need different counting.
