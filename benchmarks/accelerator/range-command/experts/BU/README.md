# Family ticket totals from seat boundaries

A row of width w has w+1 boundaries. Selecting three in order fixes the first seat, the adult and junior split, and the end. Marking an extra adult adds one boundary inside the adult group. Marking an extra junior works symmetrically.

Summing these choices across rows gives C(n+3,4) quotes and C(n+3,5) extra tickets of each kind. Each category averages (n−1)/5 extra tickets per quote for nonempty sections. Both rates are multiples of 50 cents, so adding the average extra charges to the bundle gives an exact integer price.

Through 2048 rows the quote count and price fit 40 and 21 bits respectively. For larger sections the solver cancels 24 before multiplying. With at most a trillion rows and the supplied rates, 210 bits suffice. A fixed number of word products gives a fresh big integer. Different price increments could invalidate the early division.
