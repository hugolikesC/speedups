# Reading affine assignments with one integer per row

For a short block, the reader spaces punctuation with string replacements and splits once. A running product handles multiplication before addition and subtraction. Parentheses start a nested expression. A simultaneous assignment collects every result before updating the name table. The next line sees those updates.

With B equal to 2³², two inputs x and y start as B² and B. The expression 3x − 2y + 7 gives 3B² − 2B + 7. Additional inputs extend the descending powers. Each product has a constant factor, so arithmetic preserves the weighted sum of coefficients. Python integers keep it exact even when large intermediate products cancel.

Final coefficients and offsets have magnitude at most one million. Adding half the radix at every position therefore produces independent unsigned digits. Flipping each high bit gives the signed 32-bit representation in column order.

The reader assumes valid affine input and bounded final rows. It never runs the source and keeps no plans between calls.
