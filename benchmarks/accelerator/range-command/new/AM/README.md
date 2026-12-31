# Packing counters for graded activity strips

A kit supplier packs one set of counting strips per lesson level. Level i has strips numbered from zero through i. Strip j has i + j + 1 pockets. The first pocket holds b loose counters, between one and eight. Each subsequent pocket holds e more than its predecessor, with e between one and three. Both settings stay fixed across the order.

A strip of length m needs bm + em(m − 1)/2 counters. This expression is symmetric in i and j. Summing over the full n by n square counts off-diagonal strips twice. Adding the diagonal again and halving gives exactly the requested triangle. Summing first and second powers yields n²(n + 1)/2 pockets and n(n − 1)(n + 1)(7n + 2)/24 groups of e extra counters.

The formula uses a fixed number of integer operations. The largest inputs test arithmetic at scale. The model assumes separate counters in every pocket and ignores packaging losses.
