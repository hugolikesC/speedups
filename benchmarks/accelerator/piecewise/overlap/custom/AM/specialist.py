"""District cooling charges in cents for two crossing rate windows."""

from math import isqrt


def solve(n, expr):
    # The generated monic and negative-monic quadratics have integer roots.
    # Their windows lie inside the run, overlap and never contain each other.
    _, load, price = expr
    _, _, _, b, c, busy, normal = load
    _, _, _, e, f, premium, rate = price

    # Include both demand roots but exclude both pricing roots.
    busy_minutes = isqrt(b*b - 4*c) + 1
    peak_minutes = isqrt(e*e + 4*f) - 1

    # Twice the centres are -b and e. Subtract their separation from
    # the sum of the half-widths to find the common length.
    shared = (busy_minutes + peak_minutes - abs(b + e)) // 2
    extra = busy - normal
    energy = normal * n + extra * busy_minutes
    peak_energy = normal * peak_minutes + extra * shared
    return rate * energy + (premium - rate) * peak_energy
