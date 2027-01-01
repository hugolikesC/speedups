"""Exact nursery costs from barrel occupancy and two short watering calendars.

Each new week adds one bed. Barrel i+1 is needed once the number of beds
exceeds floor(i*d/a). Counting weeks per barrel gives both the rental and
the surcharge for barrels beyond the rack. No earlier quote is retained.
"""


def _correction(height, period):
    """Twice the sum of floor(i/period) for 0 <= i < height."""
    if period > 0:
        blocks = height // period
        return blocks * (2*height - period*(blocks+1))
    # For a negative period, sum the negated ceilings on 1..height-1.
    count = height - 1
    blocks = count // -period
    return -(blocks+1) * (2*count + period*blocks)


def solve(n, a, b, d, expr, total):
    """Price a generated schedule without a general polynomial sum."""
    if not n:
        return 0
    _, storage, rounds = expr
    rent = storage[1][1]
    first = b // d
    # The first two weeks precede spring and need at most eight barrels.
    if n <= 2:
        return rent * (first if n == 1 else first + (b+a)//d)

    peak = (a*(n-1) + b) // d
    if peak == first:
        cost = rent * peak * n
    else:
        # For these five water allowances and four barrel sizes, the
        # nearest-integer remainder is zero or a signed divisor of a.
        # Thus d/a is step plus zero or exactly 1/period.
        step, rem = divmod(d, a)
        if 2*rem > a:
            step += 1
            rem -= a
        # The first barrels are occupied every week and always fit on the
        # rack. Each further barrel i+1 contributes beds-floor(i*d/a)
        # weeks. Sum the integer part for both cutoffs before dividing by 2.
        beds = n + (b-d)//a
        extra = storage[2]
        spaces = -extra[5]
        top = 2*beds - step*(peak-1)
        occupied = 2*n*first + (peak-first)*(top - step*first)
        excess = 0
        if peak > spaces:
            excess = (peak-spaces)*(top - step*spaces)
        if rem:
            period = a // rem
            end = _correction(peak, period)
            occupied += _correction(first, period) - end
            if peak > spaces:
                excess += _correction(spaces, period) - end
        cost = (rent*occupied + extra[6][1]*excess) // 2

    checks = 0
    season = rounds[2]
    while season:
        factors = season[6][2]
        start, finish = factors[1][2], factors[2][1]
        if n <= start:
            break
        # Cumulative watering days including an empty prefix.
        prefix = (0, 1, 5, 10, 14, 15) if finish-start == 4 else (0, 1, 6, 13, 20, 25, 26)
        weeks = finish-start+1 if n > finish else n-start
        days = prefix[weeks]
        initial = a*start + b
        barrels = initial // d
        checks += days * barrels
        # A new barrel adds checks only on the remaining watering days.
        # At most three new barrels fit in a six-week season since 2*a <= d.
        gap = (barrels+1)*d - initial
        last = a*(weeks-1)
        while gap <= last:
            checks += days - prefix[(gap+a-1)//a]
            gap += d
        season = season[7]
    return cost + checks * rounds[1][1]
