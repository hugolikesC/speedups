# Counting cuts from the edges of a panel

The solver uses the symmetric geometry of the generated display panels. Let s be the span n minus one. Each opening test expands to (2x − s)² > s² − c, where c is the supplied constant for that row. The generator guarantees a nonnegative right side. Its integer square root t is the greatest forbidden horizontal distance in half pitches.

On the left, a centre qualifies exactly when 2x < s − t. For panels with at least two columns, t never exceeds s. The number of qualifying columns on that side is therefore (n − t) divided by two, rounded down. Reflection supplies the other half. Equality excludes a cut even at a perfect square.

Multiplying by the perimeters and adding one fixing per distinct end gives millimetres. Two integer roots replace the column scan. Changing the quadratic coefficients or moving the artwork off centre would require another derivation.
