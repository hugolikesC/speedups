# Reading affine updates with signed integer digits

Let B be 2 raised to the 21st power. Assign the original variables the successive powers B, B squared and so on. An affine expression then becomes one integer. Its lowest digit holds the offset and each higher digit holds a coefficient.

Addition, subtraction and multiplication by a constant preserve this substitution exactly. Intermediate coefficients may cross digit boundaries because the reader postpones extraction until the end. Adding half a base before shifting selects the nearest quotient. The signed remainder is unique because each final entry has magnitude at most one million, less than half the base.

The reader splits assignments and tracks signed products inside parentheses. A parallel assignment collects every value before updating the name table. Copies reuse integers and equal linear parts share decoding within the call.

This method assumes the stated grammar and coefficient limits. It cannot recover arbitrary nonlinear terms. Large temporary integers increase arithmetic costs.
