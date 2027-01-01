"""Closed totals for museum admissions and workshop staffing."""


def solve_curve(data):
    n, rule = data
    join = -rule[4]
    rising = rule[5]
    initial, growth = rising[1], rising[2][1]
    # The extra desk starts draining only after the peak minute is counted.
    early = min(n, join)
    twice = early * (2 * initial + (early - 1) * growth)
    if n > join:
        peak = initial + join * growth
        drain = -rule[6][3]
        positive = min(n - join, (peak + drain - 1) // drain)
        twice += positive * (2 * peak - (positive - 1) * drain)
    return twice // 2


def solve_rounded(data):
    n, size, offset, limit, c = data
    if not n:
        return 0
    # Only staff times the linear session duration contributes. The first
    # k sessions cost k*(base + talk*k) doubled per instructor.
    talk = c[4]
    base = 2 * c[2] - talk
    start, rem = divmod(offset, limit)
    extra = (size * (n - 1) + rem) // limit
    twice = (start + extra) * n * (base + talk * n)
    if not extra:
        return twice // 2

    # Charge final staffing throughout, then remove each extra instructor's
    # prefix before arrival. After 'size' arrivals the prefix grows by
    # exactly 'limit' sessions. Team size is at most five.
    cycles, tail = divmod(extra, size)
    for i in range(min(extra, size)):
        first = ((i + 1) * limit - rem + size - 1) // size
        count = cycles + (i < tail)
        twice -= count * first * (base + talk * first)
        if count > 1:
            # Expand the prefix cost at first + j*limit and sum j and j².
            linear = count * (count - 1) // 2
            squares = linear * (2 * count - 1) // 3
            twice -= limit * ((base + 2 * talk * first) * linear + talk * limit * squares)
    return twice // 2
