# Tracking fields through simultaneous rotations

The eight examples start with a swap and end with a twelve-line block that
rotates ten fields, then rotates two interleaved groups of five. Each right
side reads the values from the start of its line. The next line sees all
the changes. In the largest case, the final value of `g` is the original
`j` minus three times the original `i`.

Shorter blocks vary target order, overlap two rotations and distinguish
similarly spelled names. One restores a running tally using different
fields after a rotation. Another cancels intermediate coefficients larger
than a signed 64-bit integer. A zero multiplier erases a dependency while
an untouched reserve keeps its initial value.

Run `python3 -IBS -bb check.py`. A restricted syntax tree walker checks
the hand-derived rows using zero, every standard basis vector and 32
additional signed inputs per block. It checks coefficient limits after
every line.
