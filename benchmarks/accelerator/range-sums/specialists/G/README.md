# Matboard volume without visiting each frame

A frame uses an outside board at size i and openings at sizes j and k. For positive n, each compatible triple corresponds to four nonnegative gaps k, j − k, i − j and n − 1 − i. They sum to n − 1.

Let C(t) count ways to choose t from n + 2. There are C(3) triples. Let x sum the first r gaps. Marking one position splits a gap, leaving n − 2 units in five gaps. Thus x sums to r C(4). Two ordered marks leave six gaps. Choosing the same gap gives 2r orders, and choosing distinct gaps gives r(r − 1). Thus x(x − 1) sums to r(r + 1) C(5).

Each rectangle’s area is quadratic in its index. The specialist combines these counts using the supplied dimensions, common pitch and thicknesses. One exact division gives cubic millimetres. The operation count is fixed, although integer widths grow. The formula assumes this specific double mat geometry and nesting.
