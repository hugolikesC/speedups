# Weekly squared collection distances

This specialist assumes the CI expression tree. Tables 0 and 1 contain rows (x, y, d, e) with coordinates and weekday and weekend weights. The expression is
`(dx*dx + dy*dy) * (p*(d0*d1) + q*(e0*e1))`,
where dx and dy subtract the second row's coordinates from the first row's. The solver reads p and q as the left factors of the two products in the pairing sum. They are normally five and two.

For each weight w, accumulate its sum W, the sums X and Y of weighted coordinates, and the sum R of w times squared distance from the origin. Expanding both squares gives
`R0*W1 + W0*R1 - 2*(X0*X1 + Y0*Y1)`.
This identity preserves within-row correlations and works even when signed weights sum to zero.

One pass per table computes both summaries with constant auxiliary space. A singleton permits direct distances instead. Empty tables give zero. Any trailing tables are unused and multiply the answer by their row counts.
