"""Price consecutive square labels by centering their side lengths.

For n labels, let c be the first side plus the last. Twice the side of
label j is c + d, where d = 2*j - (n-1) for j from 0 through n-1.
These offsets sum to zero and their squares sum to n*(n*n-1)/3.
Expanding (c+d)**2 gives total area n*(3*c*c+n*n-1)/12. The total
perimeter is 2*n*c. Both totals are integers even when c is odd.

The calculation uses a fixed number of integer operations for every
run length through 10**13. Subtracting the origin first keeps the
serial numbering out of the products.
"""


def total(first, stop, origin, feed, ink, trim):
    n = stop - first
    if n <= 0:
        return 0
    c = 2 * (first - origin) + n - 1
    area = n * (3 * c * c + n * n - 1) // 12
    return n * (feed + 2 * trim * c) + ink * area
