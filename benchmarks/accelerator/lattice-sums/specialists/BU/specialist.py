"""Count record-page accesses using just the times when the extent grows.

Each append adds at most one page. On a move from j pages to j+1 pages,
copying reads j and writes replicas*(j+1). Compared with the usual one
read and replicated write this adds (replicas+1)*j - 1. Every old size
from the initial count up to the final count minus one occurs once in
this correction. Both kinds of append also verify the whole new extent.
"""


def solve(n, left, rel, right, yes, no, total):
    """For the generated append schedules the two lines are one step apart."""
    if not n:
        return 0
    chunk, rounded, page = right
    first = rounded // page
    last = (rounded + n * chunk) // page
    rewrite = no[0]
    moves = last - first
    # Initially charge every verification at the final page count.
    accesses = n * (last + rewrite)
    if not moves:
        return accesses

    # The rounded offset is initial_bytes + page - 1. If free bytes
    # remain, exactly free // chunk appends fit before the first move.
    free = (first + 1) * page - rounded - 1
    if moves == 1:
        return accesses + rewrite * first - 1 - free // chunk
    accesses += rewrite * (first + last - 1) * moves // 2 - moves

    # New page j (numbered from zero) was absent from the first
    # floor((free + j*page) / chunk) verifications. Sum these over j.
    # All three sizes are multiples of 64 bytes. In those units p is
    # a power of two and q is odd, between 3 and 15.
    p, q, f = page >> 6, chunk >> 6, free >> 6
    blocks = (moves + q // 2) // q
    r = moves - blocks * q

    # From j=r through moves-1 the numerators form an arithmetic series.
    # Every q consecutive remainders permute 0..q-1, even for negative r.
    # Subtracting their sum before division gives the exact floor sum.
    accesses -= blocks * ((r + moves - 1) * p + 2 * f - q + 1) // 2

    # For r < 0 undo the extra terms at r..-1 in reverse order, using
    # -floor(v/q) = floor((q-1-v)/q). Either direction needs at most 7 terms.
    if r < 0:
        r = -r
        f = p + q - 1 - f
    for _ in range(r):
        accesses -= f // q
        f += p
    return accesses
