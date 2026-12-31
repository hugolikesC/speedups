# Reading affine assignments with one integer per row

The reader scans a validated block directly. It combines products before sums, reads parenthesised groups recursively and tracks which factors contain names. Each line sees all preceding updates. Parallel assignments finish reading every right side before writing any target.

Let B be 2³². For d variables the initial rows are Bᵈ through B¹, with constants in the units position. Addition, subtraction and multiplication by a constant preserve this representation by distributivity. Every intermediate calculation uses exact Python integers. Even coefficients large enough to cross digit boundaries can cancel before decoding.

Each final coefficient lies between −1,000,000 and 1,000,000. Adding 2³¹ to every digit therefore places each in the unsigned 32-bit range. Flipping its high bit gives the signed representation for unpacking in column order.

This avoids temporary coefficient vectors and keeps all state local to one call. It relies on the stated grammar and coefficient bounds. Large intermediate constants can still increase arithmetic costs.
