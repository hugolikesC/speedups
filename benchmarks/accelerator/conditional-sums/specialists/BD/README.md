# Weekly stock targets by symmetry

The solver returns total case-weeks for generated retail calendars. For a nonempty horizon, the busy season fits entirely inside it. The peak falls at 42 to 64 percent and the busy radius reaches at most 28 percent, both rounded down. The rush weeks lie inside that season. Integer square roots recover both radii. The busy increment applies on twice its radius plus one weeks. The rush increment applies on twice its radius minus one.

For extra cover, reflect the delivery slowdown about the peak if its midpoint lies to the left. Symmetry preserves its demand. The endpoint separation is the integer square root of the delay discriminant. It is at most 6 percent of the horizon, strictly less than twice the rush radius. The reflected interval therefore starts inside or beyond the rush tier and crosses only descending rates.

Three integer roots and constant storage suffice. Arbitrary quadratic coefficients need a different solver.
