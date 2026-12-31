# Summing camping margins in one pass per table

This specialist assumes the original column order and unfiltered formula. Each
row of `itineraries` combines with every row of `campsites`, `rentals` and
`packages`. An empty table makes the sum zero. Duplicate rows count separately.

Sum trip budgets, nights and campers. Also multiply nights by campers and by
cars within each trip before adding those products. Multiplying separate column
totals would pair people with nights from unrelated trips. Likewise, each tent’s
setup minutes must multiply its own labor rate.

Across tables, every pairing occurs. For example, total camper-nights times
the sum of campsite admission rates gives admission charges for all trip and
pitch pairs. Multiply that amount by the numbers of tents and packages. The
same rule scales each rental or package subtotal by the counts of the other
two options. Subtract all costs from total budgets multiplied by all three
option counts.

Work grows linearly with the combined row count. Each call uses a constant
number of Python integers and saves no state. Signed values, arbitrary row
order and unequal table sizes preserve the calculation.
