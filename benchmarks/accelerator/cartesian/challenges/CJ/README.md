# Constant shifts inside products

Adding a constant to a column adds it once for every physical row. A zero column sum can therefore become nonzero after a shift. Two shifted columns from the same table must still be multiplied within each row. In the correlated case both shifted sums vanish, yet the sum of their products is −2.

The fifth power case subtracts one from each input before raising it to the fifth power. The shifted values are 999,999, 1 and −999,999. The outer contributions cancel exactly, leaving 1. Floating-point accumulation can lose that middle unit, and fixed-width products can overflow.
