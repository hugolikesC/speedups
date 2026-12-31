# Reading affine updates with one integer per row

Assign each input variable a distinct positive power of B, where B is 2³². The first name gets the highest power. The units place holds the constant. Addition and subtraction preserve this representation. Multiplication does too because one operand must be a constant. Python integers retain the complete intermediate value, even when large terms later cancel.

The reader splits the limited alphabet into tokens and accumulates products before sums. Parentheses start nested sums. For simultaneous assignments it finishes every right side before replacing any row. Subsequent lines see those replacements.

To recover signed coefficients, add 2³¹ in every position. The coefficient limit of one million ensures each biased digit lies between zero and B minus one. Flipping each sign bit then gives ordinary signed 32-bit words for unpacking.

The reader assumes a validated block, including the constant operand rule. It never executes the text. Run `python3 -IBS -bb check.py` for independent checks.
