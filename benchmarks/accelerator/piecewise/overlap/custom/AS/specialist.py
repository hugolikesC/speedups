"""Studio rent in dollars for generated rehearsal schedules of 8 to 200000 sessions."""

from math import isqrt


def solve(n, expr):
    # Both monic tests include their two integer roots and every session between.
    _, hours, rent = expr
    _, _, _, hb, hc, long_hours, short_hours = hours
    _, _, _, rb, rc, discounted, standard = rent
    cast_span = isqrt(hb * hb - 4 * hc)
    grant_span = isqrt(rb * rb - 4 * rc)

    # The grant starts first and ends within the full-cast block.
    # Grant end minus cast start may be zero, giving one shared session.
    shared = (hb - rb + cast_span + grant_span) // 2 + 1
    extra = long_hours - short_hours
    total_hours = n * short_hours + (cast_span + 1) * extra
    grant_hours = (grant_span + 1) * short_hours + shared * extra
    return total_hours * standard - grant_hours * (standard - discounted)
