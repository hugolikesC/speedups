# Reading affine updates with packed coefficients

The reader represents each row as one Python integer in base 2³². The offset occupies the units position. Each variable begins as a different power of the base, in the order needed for the output matrix.

Addition and subtraction preserve this representation by linearity. At least one factor of every product must be a literal expression without names. That factor is an ordinary integer, so multiplication scales the whole row. Intermediate coefficients may exceed their positions because the reader postpones decoding until the end.

The final magnitude limit makes decoding exact. Adding 2³¹ in each position puts every coefficient between zero and 2³²−1. Flipping each high bit gives the signed representation for unpacking.

A stack saves the partial sum and current product at each opening parenthesis. Parallel assignments finish reading every right side before replacing any row. The reader assumes the stated grammar and coefficient bounds. It never executes the input.
