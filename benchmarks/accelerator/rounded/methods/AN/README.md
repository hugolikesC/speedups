The solver sums cubic costs in x and `y=(a*x+b)//d`. Removing the integer
slope and offset leaves steps of zero or one. If the residual ends at zero or
n−1, the whole path is affine and power sums suffice.

Otherwise sum along the upper affine line and subtract missing strips. Each
strip sums a forward difference over a prefix. Prefix lengths form another
rounded line. For mixed terms, reflecting steep slopes at least halves the
denominator each step. Scaling by six keeps cubic coefficients integral.

The scalar shortcut counts cells directly. Reductions are logarithmic in d.
Larger integers increase multiplication costs.
