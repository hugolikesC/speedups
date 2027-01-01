"""Total the mural cartons by summing over the changes in stack height.

The pad takes less than one carton. If the padded stack needs z cartons,
both pricing branches charge (z-1) times the mural area. Each increase in
z therefore adds the sum of squared side lengths from that shipment on.

Write P(t) for the sum of squares below t. For w = 2t-1 we have
24 P(t) = w³-w. Grouping the changes by the number of kits added per
shipment gives at most four progressions of t. Each has a closed sum.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    growth, bias, capacity = right
    # Subtract the supplied carton inside the floor.
    base, rem = divmod(bias - capacity, capacity)
    if n == 1:
        return base * yes[2]
    jumps = (growth * (n-1) + rem) // capacity
    start = yes[4] - 1  # Twice the initial side length minus one.
    if not jumps:
        if not base:
            return 0
        mid = start + n
        return base * n * (3*mid*mid + n*n - 1) // 12

    # Every extra carton level contributes P(side+n). Subtract P(side)
    # for the initial levels and P(side+first shipment) for each new one.
    end = start + 2*n
    answer = (base+jumps) * end * (end*end - 1)
    if base:
        answer -= base * start * (start*start - 1)

    # Level j first appears at ceil((j*capacity-rem)/growth).
    # Every growth levels that first shipment advances by capacity.
    if growth == 1:
        mid = start + (jumps+1)*capacity - 2*rem
        answer -= jumps * mid * (mid*mid - 1 + capacity*capacity*(jumps*jumps - 1))
    elif jumps <= growth:
        # At most four individual boundaries.
        top = capacity - rem + growth - 1
        for _ in range(jumps):
            w = start + 2*(top // growth)
            answer -= w * (w*w - 1)
            top += capacity
    else:
        # In each progression w has step 2*capacity and mean mid.
        # Odd centered powers sum to zero. Three times the variance
        # is capacity² times (count²-1), giving the cubic sum below.
        count, longer = divmod(jumps, growth)
        top = capacity - rem + growth - 1
        square = capacity * capacity
        for i in range(growth):
            m = count + (i < longer)
            mid = start + 2*(top // growth) + capacity*(m-1)
            answer -= m * mid * (mid*mid - 1 + square*(m*m - 1))
            top += capacity

    return answer // 24
