# Summing short cost schedules

Keep constants as integers and linear or quadratic costs as three coefficients. On an integer interval, a quadratic reaches its extrema at the endpoints or at the nearest integer to its vertex. After normalizing the sign, strict inequalities shift the constant down by one. A fixed comparison lets the solver skip an entire branch. A sign change can jump over zero, so uncertain equality tests get an exact scan.

Closed forms sum the first three powers starting at degree zero. Higher products and changing branches use lists of at most sixteen values. Both branches may then require full evaluation, and allocating lists can outweigh the savings on tiny inputs. The solver assumes valid immutable trees.
