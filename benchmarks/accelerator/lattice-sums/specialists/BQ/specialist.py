"""Bill bundles by the shelf edges they reach.

The first free slot is p. Edge j is at j*c for shelf capacity c. Since
bundle width w is less than c, each edge reached by the display belongs
to a different bundle. The first bundle end at or beyond j*c is exactly
k = (p - j*c) mod w slots past it. At k=0 the tray fits without a split.
Otherwise it costs a transfer plus rate times R(k) = k*(k+1)*(2*k+1).

Coprime w and c make every w edges visit each spill size once. The sum
of R(k) for 0 <= k < s is F(s) = s²*(s²-1)/2 by taking its difference.
That identity also prices partial cycles when spill sizes move by one.
"""


def solve(n, left, rel, right, yes, no, total):
    w, p, c = right
    standard = no[0]
    bill = n * standard
    if n <= 1:
        # A split in the first bundle has x=0 and y=1.
        if n and p+w > c:
            return yes[0] + yes[2] + yes[5] + yes[9]
        return bill
    edges = (p + n*w) // c
    if not edges:
        return bill

    # The cubic was expanded at b=p+w, with x^3 coefficient 2*rate*w^3.
    b = p+w
    square = w*w
    rate = yes[6] // (2*square*w)
    transfer = yes[0] - standard - rate*b*(b+1)*(2*b+1)
    if edges == 1:
        k = (p-c) % w
        return bill + transfer + rate*k*(k+1)*(2*k+1) if k else bill

    step = c % w
    period = square * (square-1) // 2
    if step == 1 or step == w-1:
        # Residues run from p-1 down to p-edges or from p+1 up to p+edges.
        # Use (end-edges, end] so the quotient difference counts precisely
        # the multiples of w, including a possible flush final bundle.
        end = p-1 if step == 1 else p+edges
        high, hi = divmod(end, w)
        low, lo = divmod(end-edges, w)
        flush = high-low
        # The prefix through residue r is F(r+1). Subtraction also works
        # for negative endpoints because divmod uses a nonnegative residue.
        hi += 1
        lo += 1
        hh, ll = hi*hi, lo*lo
        reach = flush*period + (hh-ll)*(hh+ll-1)//2
        return bill + (edges-flush)*transfer + rate*reach

    # Other strides only occur at widths 5, 8 and 10. Subtract a short
    # suffix from the next full cycle if it is shorter than the prefix.
    cycles, tail = divmod(edges, w)
    if tail*2 > w:
        cycles += 1
        tail = w-tail
        pos, stride, sign = p, step, -1
    else:
        pos, stride, sign = p-step, -step, 1
    bill += cycles * ((w-1)*transfer + rate*period)
    extra = 0
    for _ in range(tail):  # At most five edges.
        k = pos % w
        if k:
            extra += transfer + rate*k*(k+1)*(2*k+1)
        pos += stride
    return bill + sign*extra
