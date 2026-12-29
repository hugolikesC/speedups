# Shipping volume bands with a packing insert

A packing desk receives product volumes in cubic millimetres. Its catalogue records whole centilitres, rounded up. Dispatch adds a fixed 25 cL insert to each order and assigns one band per started half litre. The result is a volume category for each product in input order. The rule assumes additive volumes and leaves shape, weight and carton fit to separate checks.

A product of 1,250,000 cubic millimetres occupies 125 cL. Adding the insert brings it to exactly 150 cL, or three bands. One more cubic millimetre raises the catalogue entry to 126 cL. The packed volume then requires four bands.

## Distinct products with shared catalogue entries

Each synthetic volume lies in an interval one centilitre wide, open on the left and closed on the right. The seed sets the starting point. The position modulo k selects the interval, and the position itself selects a finer offset inside it. The steps of 137 intervals and 433 cubic millimetres are each coprime to 10,000. Within the limit of 8,192 records, different residues select different intervals and different positions always get different offsets. Even if all records share one catalogue entry, their raw volumes remain distinct.

A table keyed by catalogue volume could share the dispatch calculation across products. Here that calculation is only an addition and a division, so a lookup and its setup may cost more than recalculating it.

## Round once

Every band leaves a whole number of centilitres for the product after the insert. Rounding the product up to a whole centilitre cannot move it past a limit it already meets. The smallest fitting band is therefore unchanged if the desk works directly in cubic millimetres.

The batch implementation adds 250,000 cubic millimetres for the insert and 499,999 to round up when dividing by 500,000. Two built-in operations stream the values into the result without storing a table or an intermediate sequence. The iterators add setup work for very short requests. The simplification depends on the exact alignment of the band limits with the catalogue units.
