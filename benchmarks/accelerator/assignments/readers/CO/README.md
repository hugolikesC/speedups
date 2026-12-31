# Reading affine updates with signed integer digits

Give input number i, counted from one, the value B raised to i, where B is 2²¹. An integer offset occupies the units place. Each variable now holds one integer representing its entire affine row. Addition, subtraction and multiplication by constants preserve this representation exactly. Even a large product that cancels later needs no intermediate decoding.

The reader separates arithmetic tokens and keeps a running sum and signed product for each parenthesis level. It reads all expressions on a line before replacing their targets. Subsequent lines see the updated integers. Source text never runs as Python.

Each final coefficient has magnitude at most one million, below half the base. The signed low digit is therefore unique. Removing it and shifting reveals the next coefficient. Decoding happens once per output row.

This method assumes the specified grammar and coefficient bounds. Products involving two variable expressions would mix digit positions and invalidate the result.
