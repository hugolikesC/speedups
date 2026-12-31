# Shared metres across bus departures

Each pair of lines contributes the shorter route length multiplied by both departure counts. For shorter line j, length times frequency is quadratic in j. Express it using the binomial coefficients C(j,k) for k from zero to two.

Summing C(j,k) over j below i gives C(i,k+1). To multiply by the longer line’s frequency, use i C(i,k) = k C(i,k) + (k+1) C(i,k+1). Summing again leaves four terms from C(n,2) through C(n,5). Equal frequencies require only pairs and triples.

The solver uses a fixed number of arithmetic operations. Bounds from the generator allow signed 64-bit arithmetic on small networks. Larger products use arbitrary precision before exact division. These bounds assume the supplied corridor dimensions, frequency ranges and at most one trillion lines.

The independent control counts shared road segments on six small networks and interpolates the total using exact rational arithmetic.
