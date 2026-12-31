# Warranty reserve for a production run

A manufacturer sets aside a fixed number of cents for each unit shipped. The first batch has index zero. Batch volume increases by a fixed number of units per batch until the line reaches capacity. The requested budget is the sum of batch volumes times their applicable rates.

One supplier lot carries an extra warranty provision. Its first and last batch indices are chosen from percentages of the planned run. The product of the differences between the current index and those endpoints is nonpositive exactly inside the lot, including both endpoints. A supplier allowance reduces the surcharge for the final half of affected batches, rounded down. The credit never exceeds the surcharge.

The direct loop recovers both endpoints once using an exact integer square root. It assumes consecutive affected batches and fixed rates. The synthetic amounts illustrate budgeting rules without predicting actual claim rates or repair costs.
