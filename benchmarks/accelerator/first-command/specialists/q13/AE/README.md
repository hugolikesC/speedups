# Counting choices from pooled shelf supplies

For one shelf, choosing a liner does not change the compatible rails or mounting kits. Summing physical units over matching lots in each category and multiplying the three sums counts every permitted combination. Issued units are subtracted once per lot. Duplicate deliveries still contribute separately.

One array indexed by millimetres holds all three categories because board thicknesses, shelf depths and rail lengths occupy disjoint ranges. Adding the four rail totals from longest to shortest makes each entry include every longer rail that can be trimmed. Missing lengths start at zero.

A single bay with one lot per category needs no array. Beyond 54 survey rows, grouping identical rows limits the final products to nine profiles times six shelf counts. Work is linear in the input for this catalogue. New rail lengths or overlapping dimension ranges would require changing the index.
