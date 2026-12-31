# Summing inventory exposure across delivery scenarios

This specialist assumes CJ’s fixed expression and reads the first three tables in order. Inventory rows contain stock, reservations, daily demand d and target. Let x be stock minus reservations minus target. Windows contain promised day, late day and their respective weights. Quotes contain cartons, units per carton, price per carton and freight. Let u be cartons times units per carton and c be cartons times price per carton plus freight.

The score charges 100c plus the weighted squared gaps (x + u − day × d)² for both dates. Sum the weights, weighted days and weighted squared days into H0, H1 and H2. The combined penalty for each inventory and quote pair becomes

    H0 (x + u)² − 2 H1 d (x + u) + H2 d²

Expanding this expression separates the two tables. Sum xd within inventory rows to preserve correlation. Multiply total quote cost by 100 and both other table sizes. Extra unused tables multiply the result by their lengths. The solver assumes no normalization of the weights.
