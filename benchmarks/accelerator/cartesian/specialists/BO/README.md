# Summing screen-printing margins

`solve` assumes the fixed BW expression without validating `expr`. Its tables,
in order, are orders (finished units u, proofs p, colours c, sale price v),
suppliers (blank price b, rebate d, band cost h, freight f), inks (price
per kilogram k, grams per pass g, residue r, mixing fee m) and crews
(setup s, wash w, minutes per pass t, rate a).

With `T = u + p`, each combination earns this margin in thousandths of a cent.

    1000 * (u*(v-h) - f - T*(b-d) - c*a*(s+w+T*t)) - c*(1000*m + k*(r+T*g))

Expand the products and sum each table's factors together, preserving
correlations within rows. For example, multiply the sum of `c*T` over
orders by the sum of `k*g` over ink quotes. This pass cost repeats for
every supplier and crew pairing. Each term includes the row counts of
all omitted tables.

Each table needs at most one pass. If `c` and `c*T` both sum to zero,
the solver needs only the lengths of the ink and crew tables. Duplicate
rows count separately. An empty table makes the total zero.
