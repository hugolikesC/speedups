# Strict cutoffs and equal keys

A strict comparison excludes the entire run of equal keys. A search that stops one position into that run can admit a duplicate. Swapping operands also reverses which side of the boundary qualifies.

In the auction example, bids before the cutoff contribute eight and negative three, totaling five. Admitting both bids at the cutoff gives 105. In the payout example six qualifying contributions cancel. The overtime example also returns zero, with no qualifying choices.

The checker compares the syntax trees with the handwritten comprehensions and counts ties that pass every other condition at each strict boundary.
