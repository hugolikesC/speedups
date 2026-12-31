# Reading affine assignments with one integer per row

Give each initial variable a different positive power of 2³², with the first name at the highest power. The units digit holds the offset. Addition, subtraction and multiplication by constants preserve this representation because every permitted expression is affine.

The reader scans each expression directly. It keeps a subtotal and a signed product, saving both at opening parentheses. A tuple assignment reads every value before replacing any row. The next line sees the updated rows.

Python integers retain the entire value even when temporary coefficients cross digit boundaries. Only the final coefficients need decoding. Adding 2³¹ to every digit puts each bounded coefficient in unsigned range. Toggling its high bit then gives the signed 32-bit representation.

The reader assumes the stated grammar and coefficient bounds. It neither executes source nor validates general Python syntax. Scanning costs grow with the text and integer sizes. Decoding produces the full matrix, including unchanged rows.
