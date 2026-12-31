"""Exact warranty reserves for a production ramp and one supplier lot."""

from math import isqrt


def _units(stop, initial, growth, ramp, capacity):
    """Units in batches [0, stop) across both production phases."""
    rising = stop if stop < ramp else ramp
    return (rising * (2 * initial + (rising - 1) * growth) // 2
            + (stop - rising) * capacity)


def solve(n, expr):
    if not n:
        return 0

    _, volume, rate = expr
    ramp = -volume[4]
    growth, capacity = volume[5][2][1], volume[6]
    _, _, _, b, c, affected, normal = rate
    _, gross, credit = affected
    surcharge = gross - normal
    covered, adjustment = -credit[4], credit[5]

    # The discriminant is the squared distance between integer endpoints.
    distance = isqrt(b * b - 4 * c)
    first = (-b - distance) // 2
    stop = first + distance + 1
    if first >= ramp:
        # Only standard-rate batches run below capacity. Their deficits
        # are growth times ramp, ramp-1, ..., 1.
        rates = n * normal + (distance + 1) * surcharge + (stop - covered) * adjustment
        missing = growth * ramp * (ramp + 1) // 2
        return capacity * rates - normal * missing

    initial = volume[5][1]
    total = _units(n, initial, growth, ramp, capacity)
    end = _units(stop, initial, growth, ramp, capacity)
    affected_units = end - _units(first, initial, growth, ramp, capacity)
    covered_units = end - _units(covered, initial, growth, ramp, capacity)
    return normal * total + surcharge * affected_units + adjustment * covered_units
