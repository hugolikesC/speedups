# Case-sensitive range names

The first four examples expose readers that fold identifier case or split clauses inside names. One pairs single-letter indices with similarly paired parameters. Another uses capitalized spellings of the language tokens. A five-loop sum uses all eight capitalizations of abc, assigning five to indices and three to parameters. The fourth mixes keyword fragments, digits and underscores with adjacent minus signs.

The remaining cases check an empty range with a signed literal, differently grouped products at the degree limit, sparse coefficient rows and an 800-character input with uneven spacing. Multiplication by zero and subtraction of equal values must remain visible in the returned tree.

The expected rows and trees are written by hand. The checker walks Python syntax nodes independently, collecting bound terms and preserving the exact grouping of the summand.
