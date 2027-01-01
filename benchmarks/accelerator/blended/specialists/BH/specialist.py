"""Courier invoices from the first dispatch requiring each extra bag."""

from math import gcd, isqrt


def _starts(h, d, linear, bias, scale):
    """Sum the first dispatch indices for bag levels 1 through h."""
    return (h * (d * h + linear) + bias) // scale


def solve(n, a, b, d, expr, total):
    """Price all runs, add the detour mileage, then apply pallet rebates."""
    if not n:
        return 0
    _, gross, credit = expr
    _, travel, unloading = gross
    _, route, rates = travel
    driving, freight, handling = rates[1], rates[2][1], unloading[1]

    # The calendar has two integer roots including both detour endpoints.
    _, _, _, _, slope, product, detour, normal = route
    gap = isqrt(slope * slope - 4 * product)
    start = (-slope - gap) // 2
    stop = start + gap + 1
    if stop > n:
        stop = n
        start = min(start, n)
    extra = detour - normal
    distance = n * normal + (stop - start) * extra

    # The opening dispatch has at most nine bags, below every rebate tier.
    first = b // d
    last = (a * (n - 1) + b) // d
    if first == last:
        return distance * (driving + freight * first) + n * handling * first

    # Dividing out the common factor preserves the floored bag counts.
    g = gcd(a, d)
    if g > 1:
        a, b, d = a // g, b // g, d // g

    # Bag j first appears at ceil((d*j-b)/a). Its rounding correction
    # in the numerator is (b-d*j) % a. These residues permute 0..a-1
    # each period. Replacing them by their mean leaves a doubled error
    # at most r*(a-r) for r leftover terms. Since a <= 4 this is at most
    # a. Equality needs a=4 and two residues, either {0,1} or {2,3}.
    # The first residue therefore selects the direction of half ties.
    linear = d + a - 1 - 2 * b
    scale = 2 * a
    bias = a - (2 * ((b - d) % a) < a)

    # Through run t-1, each bag j contributes t minus its starting index.
    # Subtract the same primitive at zero to clip negative starting indices.
    end_value = last * n - _starts(last, d, linear, bias, scale)
    bags = end_value + _starts(first, d, linear, bias, scale)
    low = (a * start + b) // d
    high = (a * (stop - 1) + b) // d
    detour_bags = high * stop - low * start
    if high != low:
        detour_bags += _starts(low, d, linear, bias, scale)
        detour_bags -= _starts(high, d, linear, bias, scale)
    price = distance * driving + bags * (normal * freight + handling)
    price += extra * freight * detour_bags

    if last > 12:
        for tier in credit[1:] if credit[0] == "+" else (credit,):
            limit, saving = -tier[5], tier[6][1]
            if last > limit:
                excess = end_value - n * limit + _starts(limit, d, linear, bias, scale)
                price -= saving * excess
    return price
