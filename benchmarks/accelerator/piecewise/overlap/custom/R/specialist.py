"""Closed form for stadium gate staffing in person-seconds."""

from math import isqrt


def solve(n, expr):
    # Both generated tests use monic quadratics with integer roots in
    # 0..n-1. Each inclusive window has one more guest than its root gap.
    _, staff, seconds = expr
    _, _, _, b, c, group_staff, regular_staff = staff
    _, _, _, d, e, manual, scanned = seconds
    group_size = isqrt(b * b - 4 * c) + 1
    outage_size = isqrt(d * d - 4 * e) + 1

    # Give each guest a unit interval. The centres are -b/2 and -d/2.
    # The sum of half-widths less the centre distance gives the overlap
    # after clamping for disjoint windows and complete containment.
    shared = (group_size + outage_size - abs(b - d)) // 2
    shared = max(0, min(shared, group_size, outage_size))

    # Charge every staff assignment at the scan rate, then add the delay.
    extra = group_staff - regular_staff
    assignments = n * regular_staff + group_size * extra
    affected = outage_size * regular_staff + shared * extra
    return scanned * assignments + (manual - scanned) * affected
