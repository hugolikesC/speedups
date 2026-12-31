# Reading affine assignments with signed digits

The reader assigns successive powers of 2²¹ to the input variables.
The units digit represents the constant. A row with offset c and coefficients
a and b therefore has integer value `c + a*B + b*B*B` for base B.

Addition, subtraction and multiplication by a constant preserve this
representation exactly. A small parser accumulates signed products before
adding them, saving a frame for each parenthesis. Parallel assignments
compute every new value before updating the name table. No source runs.

Only the final rows need decoding. Adding half the base before extracting
each low digit handles negative coefficients. The promised magnitude limit
of one million is below half the base, so every digit is unique.
Intermediate terms can be larger and cancel exactly.

This relies on the restricted grammar and coefficient bound. It assumes
valid inputs. Run `python3 -IBS -bb check.py` to compare against independent
calculations at zero, unit vectors and additional signed points.
