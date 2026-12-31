# Reading affine assignment blocks

Each variable starts as a row of the identity matrix with a zero offset. The reader splits assignments at the equals sign and separates simultaneous values at commas. Bare names reuse their immutable rows. For arithmetic, a small punctuation scanner groups products before additions and subtractions. Parentheses start a nested group.

A scalar represents an expression containing only integer literals. A row represents an expression containing a variable, even when cancellation makes every coefficient zero. Scaling a row multiplies its offset too. Adding a literal changes only that offset. These operations preserve the exact value for every initial state.

Parallel targets receive their new rows together after all expressions on the line have been read. Later lines see those updates. The final rows retain the caller’s name order.

This reader assumes the bounded assignment grammar. It neither executes source nor validates general Python. Run `python3 -IBS -bb check.py` for numerical comparisons and boundary cases.
