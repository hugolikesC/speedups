# Heading-weighted document length differences

For each row let x be the length in field 3 and w be one plus the heading count in field 2. For left lengths x and right lengths y, expanding the squared gap gives the left weight's contribution as

    sum(w x²) count(y) − 2 sum(w x) sum(y) + sum(w) sum(y²)

Swapping sides supplies the right weight's contribution. Each table takes one linear scan with constant auxiliary space under the input limits. Repeated rows contribute separately.

All ordinary sums and weighted lengths have magnitude at most 16,384 × 1,000,001 × 1,000,000. One weighted square has magnitude at most B = 1,000,001 × 1,000,000². Whenever the running sum exceeds MaxInt64 − B in magnitude, it moves into a big.Int subtotal before another addition.

With zero subtotals and each product bounded by MaxInt64 / 8 in magnitude, all eight contributions counting doubled terms twice fit together. Otherwise big.Int handles the full combination, including cancellations.
