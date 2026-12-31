# Advancing periodic affine updates

Each map stores a linear part and one offset column. Separate input and output buffers preserve simultaneous reads. Composing each step on the left builds the period in schedule order. Binary powering applies selected powers to the state before running the remaining steps. If a compact power equals its square, one application covers any positive number of remaining copies. Short runs use at most 32 literal steps.

The engine tracks maximum magnitude bit lengths for linear coefficients and whole blocks. Signed machine arithmetic requires each product below 2⁵⁸ in magnitude and each offset below 2⁶². Even sixteen products plus the offset fit. Otherwise the operation promotes its operands before multiplying.

Completed fields and map entries above 4,096 bits cause a decline. Dot products allow cancellation first. At most sixteen products and one offset need at most 8,197 bits temporarily.

For d fields, p steps per period and r complete periods, the engine uses O(d²) storage and O(d³(p + log(r+1))) bounded arithmetic operations.
