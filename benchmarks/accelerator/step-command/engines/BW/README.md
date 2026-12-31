# Skipping repeated changes in integer schedules

`Try` reads each step from the previous state and writes a separate vector. It runs short jobs directly. For longer runs it inspects up to four complete periods before building a matrix.

Let F be one period with linear part A. A repeated state permits skipping whole cycles. Suppose two states u and v, separated by s periods, have the same change under F. Subtraction gives A(v − u) = v − u. Every subsequent group of s periods from u therefore adds exactly v − u. The solver scales this displacement and executes the leftover periods.

Otherwise two fixed buffers hold successive affine powers. The solver composes steps in order, squares the period map and applies selected powers to the state after four periods. It finishes with the requested partial period.

With d fields, p steps per period and q periods, worst-case work is O((p + log(q + 1))d³). Bounds certify small dot products. Larger operations use signed overflow checks. An oversized intermediate can trigger fallback even when the answer fits.
