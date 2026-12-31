# Reading affine updates with positional arithmetic

The reader maps each input variable to a distinct power of 2³², in descending order. The units place holds the offset. A copy or literal needs only a lookup or integer conversion. A small arithmetic parser handles products before sums and keeps track of variable use in parentheses. Assignment lists collect every right side before changing the current values.

Addition, subtraction and multiplication by a constant preserve this encoding. Intermediate coefficients may cross digit boundaries because Python retains the entire integer. Only the final decoding relies on the promised coefficient bound.

Adding 2³¹ to every final digit makes all digits nonnegative and smaller than 2³². Flipping each high bit then gives the signed representation that the reader unpacks in variable order. A single variable needs just one quotient and remainder.

The method assumes valid input in the specified grammar. Variable products and unrestricted output magnitudes would invalidate the argument.
