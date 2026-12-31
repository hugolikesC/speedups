# Recovering an affine step from one packed input

The reader spaces out five operator and grouping characters, then reads each line as arithmetic data. It keeps a running sum and a signed product. Parentheses save both on a stack. Parallel assignments collect all right sides before updating any variable.

Let B be 2³². For d input fields, assign them the values Bᵈ through B¹ in caller order. An integer literal occupies the units position. Addition and subtraction preserve this representation. Multiplication does too because one operand is constant. Python integers retain the exact value even when intermediate terms span many positions.

Each final coefficient and offset lies within one million of zero. Adding 2³¹ at every position therefore leaves separate nonnegative digits below B. Flipping each sign bit converts them into signed 32-bit words for unpacking.

The reader assumes the specified valid grammar and coefficient bound. Variable products would mix positions. No parsed plans or results survive the call.
