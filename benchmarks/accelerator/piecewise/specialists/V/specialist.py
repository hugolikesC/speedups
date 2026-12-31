"""Sum the lighting bill using bank-nights in two overlapping windows."""

from math import isqrt


def _bank_nights(stop, count):
    if stop < count:
        return stop * (stop + 1) // 2
    return count * stop - count * (count - 1) // 2


def solve(n, expr):
    if not n:
        return 0
    _, (_, kw, active), (_, hours, rate) = expr
    count = active[6]
    normal, extended = hours[5], hours[6]
    peak, base = rate[5], rate[6]

    # Each discriminant is the squared distance between two integer dates.
    festival_sum = -hours[3]
    winter_sum = -rate[3]
    festival_span = isqrt(festival_sum * festival_sum - 4 * hours[4])
    winter_span = isqrt(winter_sum * winter_sum - 4 * rate[4])
    first = (festival_sum - festival_span) // 2
    winter = (winter_sum - winter_span) // 2
    end = first + festival_span + 1

    # The winter window starts inside the festival and ends no earlier.
    # Once the ramp is over, the three spans have constant bank counts.
    if first >= count - 1:
        all_nights = count * n - count * (count - 1) // 2
        festival_nights = count * (festival_span + 1)
        winter_nights = count * (winter_span + 1)
        overlap = count * (end - winter)
    else:
        all_nights = _bank_nights(n, count)
        to_end = _bank_nights(end, count)
        to_winter = _bank_nights(winter, count)
        festival_nights = to_end - _bank_nights(first, count)
        winter_nights = _bank_nights(winter + winter_span + 1, count) - to_winter
        overlap = to_end - to_winter

    premium = peak - base
    normal_cost = normal * (base * all_nights + premium * winter_nights)
    extra_cost = (extended - normal) * (base * festival_nights + premium * overlap)
    return kw * (normal_cost + extra_cost)
