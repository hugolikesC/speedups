"""Count trays by the order size where each additional tray first appears.

The spares add at most one tray. Both branches therefore charge the right
line z times (k+1) squared for k kits. Let A and B be the first and last
values of z. Start with B trays everywhere. For each t from A to B-1,
subtract one tray through the last order that fits t trays. The first
order too large for t trays has k = L(t) = 1 + (t*d-spares)//pieces.

The subtracted prefix sums squares up to L(t), since its last kit count
is L(t)-1. We use 24 times the sum of squares up to j, which is v³-v
for v=2*j+1. L(t+pieces)=L(t)+d gives at most eleven progressions,
regardless of the number of orders.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    pieces, bias, d = right
    first = bias // d
    if n == 1:
        return first * no[2]
    last = (bias + (n-1)*pieces) // d
    if n == 2:
        return first*no[2] + last*(no[2] + no[4] + 1)

    # no[4] is twice (starting kit count + 1). The initial prefix
    # occurs B-A times in the subtractions, leaving coefficient -A.
    start = no[4] - 1
    end = start + 2*n
    value = last*end*(end*end-1) - first*start*(start*start-1)
    changes = last - first
    if not changes:
        return value // 24

    spares = bias - left[1]
    offset = first*d + pieces - spares
    if changes <= pieces:
        for i in range(changes):
            v = 2*((offset + d*i)//pieces) + 1
            value -= v*(v*v-1)
        return value // 24

    # Peel off a short leading block. The remaining progressions have
    # equal length q, with v advancing by 2*d each step. About the mean
    # m, odd centered moments vanish and the variance is d²*(q²-1)/3.
    # Thus sum(v³-v) = q*m*(m² + d²*(q²-1) - 1).
    q, tail = divmod(changes, pieces)
    shift = (q-1)*d
    adjust = d*d*(q*q-1) - 1
    block = 0
    for i in range(pieces):
        v = 2*((offset + d*i)//pieces) + 1
        if i < tail:
            value -= v*(v*v-1)
            v += 2*d
        m = v + shift
        block += m*(m*m + adjust)
    return (value - q*block) // 24
