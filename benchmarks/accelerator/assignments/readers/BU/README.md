# Folding a block of affine assignments

The reader gives each input variable a distinct power of 2³², with the units position reserved for the constant. One Python integer then represents a complete row. Adding or subtracting rows preserves this representation by distributivity. Each multiplication has a constant side, so it scales the other row exactly. Intermediate terms can cross field boundaries and cancel because no digits are extracted during arithmetic.

The reader folds each signed product into a running sum. Parentheses save the surrounding sum and product on a local stack. Parallel assignments collect every result before updating any name. Later lines see the updates.

Each final coefficient lies between −1,000,000 and 1,000,000. Adding 2³¹ at each position makes every digit fit independently. Flipping each sign bit yields signed 32-bit fields for unpacking in name order.

This method assumes valid input in the specified grammar and bounds. The checks recover coefficients independently from the origin and unit vectors.
