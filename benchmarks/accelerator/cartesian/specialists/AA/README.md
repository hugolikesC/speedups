# Plastic mass across railway kit choices

This specialist accepts only the fixed AY formula. It takes four tables in order and leaves the expression argument unparsed. Starter rows B and lot mass rows M both list straights, curves, turnouts and buffer stops. An expansion row (loops, length, sidings, depth) supplies the piece vector
`E = (loops × length + sidings × depth, 0, 2 × loops + sidings, sidings)`.
An order (cartons, capacity, attached, loose) supplies `K = cartons × capacity` starters and `X = K × attached + loose` expansions.

Each combination contributes `K × (B · M) + X × (E · M)` milligrams. Form the products within each row before adding. Distributivity across independent table choices then gives
`sum(K) × (sum(B) · sum(M)) × expansion row count`
plus
`sum(X) × (sum(E) · sum(M)) × starter row count`.

Each term includes the number of choices for its unused table. An empty table makes the answer zero. The calculation uses one pass at most per table and a fixed number of integer accumulators.
