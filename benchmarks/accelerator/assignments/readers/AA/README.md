# Reading affine updates with one integer per row

The reader separates arithmetic punctuation with spaces and scans each expression once. A running product includes the sign of its term. A subtotal holds earlier terms. Parentheses save these two integers on a stack. Parallel assignments finish reading every value before replacing any row. Later lines see those replacements.

Let B be 2 raised to 21. Input variables initially stand for successive powers of B starting at B itself. Constants occupy the units position. Addition and subtraction preserve this representation. Every multiplication has a constant operand, so ordinary integer multiplication scales the entire row. Intermediate terms may grow and cancel without truncation.

Adding 2 raised to 20 to each final digit moves all allowed coefficients into the range from zero through B minus one. Extracting each digit and removing that bias recovers the signed matrix exactly.

This method assumes valid affine blocks and bounded final coefficients. It performs no source execution.
