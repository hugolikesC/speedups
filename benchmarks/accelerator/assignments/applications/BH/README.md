# Counting stitches in a widening knitted panel

A row counter tracks a knitted panel with a fixed border on each side. Shaping rows add two or four stitches inside the borders. Return rows keep the same width. Each tick completes one row.

The saved state gives the live panel width, stitches per border, increases for the next two rows, stitches formed so far and completed rows. The initial cast-on is excluded. Counting after the increase includes each new loop on the row where it first appears. Swapping the increases preserves the pattern when resuming halfway through a pair.

Each complete pair increases the width by the same amount. Pair totals therefore form an arithmetic progression. After t rows, every affine coefficient and offset has magnitude at most (t+1)², below 2¹⁰⁰ through 10¹⁵ ticks. The model assumes no decreases, skipped stitches or changes of pattern.
