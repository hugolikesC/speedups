# Reading affine assignments with one integer per variable

The reader scans each expression directly. A running product handles multiplication before addition and subtraction. Opening a parenthesis saves the current sum and signed factor. Parallel assignments finish every read before updating any target. Later lines see those updates.

Let B be 2²¹. Give the first variable the value B, the second B² and so on. The constant occupies the units position. Every product has a constant operand, so every expression stays affine. Arithmetic on these chosen inputs packs the coefficients into one integer without building a vector at each operator. Exact arithmetic preserves cancellations even when intermediate coefficients cross digit boundaries.

After the final line, add 2²⁰ at every digit position. Each coefficient and offset lies between −1,000,000 and 1,000,000, so each shifted digit fits independently. Masking and shifting recover the whole row.

The scanner assumes the supplied grammar and bounds. It never executes the source. Independent syntax tree walks check each row using zero and unit inputs.
