# Bundle totals for paint promotions

The solver uses BD’s fixed six tables, join columns and district label. Each dictionary entry stores a count of physical choices and the sum of their credit products.

For paint, group tins by base. Attach the matching total to each shade and accumulate by card. For rollers, group the smaller of the sleeve and tray tables by fitting. Each matching row on the other side contributes all those choices. Attach these pairs to frames and accumulate by family.

Each offer independently combines its paint and roller choices. Distributivity gives the product of their credit sums, scaled by signed placements. Counts multiply even when credits cancel. Only missing matches exclude an offer.

The dictionaries accept sparse signed keys in any order. They can store many entries that no offer uses. A different join schema requires changing the solver.
