"""Sum the workshop's staging fees in constant time.

The generator puts slot zero at age drop - cycle in the current cycle.
There is one delivery per cycle and pickup follows after d slots, before
the next delivery. Only ages 0 through d - 1 incur fees. For t charged
slots from the start of a cycle, twice the cost is F(t) = t*(a + extra*t)
where a = 2*base - extra. A prefix ending after pickup uses F(d).

Count cycles from the delivery preceding or coinciding with slot zero.
Add the ending prefix and subtract the starting prefix, factoring their
difference so the same formula also covers a review within one cycle.
"""


def total(params) -> int:
    n = params["n"]
    if not n:
        return 0
    cycle = params["cycle"]
    drop = params["drop"]
    d = drop - params["pickup"]
    start = drop - cycle
    cycles, end = divmod(start + n, cycle)

    # Clip both prefixes only after accounting for the initial phase.
    if start > d:
        start = d
    if end > d:
        end = d

    extra = params["extra"]
    a = 2 * params["base"] - extra
    twice = cycles * d * (a + extra * d)
    if start != end:
        twice += (end - start) * (a + extra * (end + start))
    return twice // 2
