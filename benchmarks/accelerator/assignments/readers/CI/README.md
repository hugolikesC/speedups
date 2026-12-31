# Reading affine assignments with positional arithmetic

Give each input a distinct power of 2³² and leave the units place for the offset. The reader stores one integer per name. Unchanged fields retain their original powers. A product accumulates before addition or subtraction, and parentheses start a nested calculation. Each simultaneous assignment reads every right side before updating the dictionary.

Substitution preserves addition, subtraction and multiplication by a constant. Every intermediate integer therefore represents the correct expression at these powers. Even a temporary coefficient that crosses a digit boundary is safe because nothing is unpacked during arithmetic.

The reader concatenates the final rows in input order. Adding 2³¹ at every position makes each bounded coefficient an unsigned digit without carry. Flipping each sign bit then gives signed words for a single unpacking pass.

This method assumes valid affine syntax and the promised coefficient bounds. Nonlinear products or larger final coefficients could mix positions and invalidate the result.
