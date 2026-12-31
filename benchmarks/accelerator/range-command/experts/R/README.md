# Loaded travel across a tile display

For a nonempty display, the four ordered indices divide the distance
from zero to n minus one into five nonnegative gaps. Every split gives
one tile movement in each direction. This gives 2 C(n+3, 4) trips.
By symmetry each gap contributes one fifth of the total distance in
index units. Depth spans one gap and stack position spans three.

The four consecutive factors in the trip count pair into n(n+3) and
n(n+3)+2. Through 4,096 trays each pair is below 16,800,000. Applying the
divisors before multiplying by millimetres keeps all intermediate values
within signed 64 bits. Larger displays use arbitrary precision for the
product and exact division by sixty. The paired factors themselves switch
to arbitrary precision above three billion trays.

The calculation takes a fixed number of operations and assumes the
specified dimensions, stack ordering and loaded return trips.
