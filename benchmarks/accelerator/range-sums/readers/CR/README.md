# Reading affine stops and preserving the summand

The reader imports no modules and keeps no plan between calls. Required spaces around each for keyword let a string split isolate the clauses without splitting identifiers such as before. Each clause registers its index after reading the stop. A lone parameter supplies the offset directly with zero coefficients. For a sum, constants and parameters contribute to column zero. Each earlier index adds its multiplier to its own column, including repeated occurrences.

The expression reader saves a partial product and a pending addition or subtraction at each parenthesis level. It joins product factors first, then joins additive terms from left to right. A minus in operand position introduces a negative literal. It preserves operations even on constants.

This trades temporary strings for simple parsing. It assumes the specified valid grammar and leaves input validation to the caller.
