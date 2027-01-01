"""Exact rehearsal costs for slots lasting two or three weekly gains."""


def total(params) -> int:
    """Sum both slot counts by rounding one quadratic for each schedule.

    Write p = slot // gain and a = initial minutes // gain. Since a slot
    is exactly p gains, the count in week x is (a + x) // p. Replacing
    each remainder by its mean (p - 1) / 2 gives n*(2*a + n - p)/(2*p).

    Each complete cycle has exactly that mean. For p in {2, 3} a partial
    cycle contains one remainder or omits one. Its sum differs from the
    mean estimate by at most (p - 1) / 2 before division by p, hence by
    less than half a slot afterwards. Rounding the total is therefore
    exact. This bound need not hold for longer cycles.
    """
    n = params["n"]
    gain = params["gain"]
    p = params["slot"] // gain
    # Adding half the denominator rounds to the nearest integer.
    base = n * (n - p) + p
    scale = 2 * n
    divisor = 2 * p
    local = (base + scale * (params["room"] // gain)) // divisor
    requested = (base + scale * (params["booked"] // gain)) // divisor

    # The half-slot lead makes the weekly shortfall either zero or one.
    return local * params["rate"] + (requested - local) * params["hire"]
