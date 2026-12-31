"""Daily rent in cents for the generated street market layout."""

from math import isqrt


def solve(n, expr):
    # Each rule is monic with distinct integer roots inside the street.
    # The wide section starts first and ends inside the premium section.
    _, _, _, w, wc, wide, normal = expr[1]
    _, _, _, p, pc, premium, base = expr[2]
    wide_span = isqrt(w * w - 4 * wc)
    square_span = isqrt(p * p - 4 * pc)

    # Count both endpoints. The overlap runs from the smaller square
    # root (-p - square_span)/2 to the larger frontage root (-w + wide_span)/2.
    overlap = 1 + (wide_span + square_span + p - w) // 2
    extra = wide - normal
    street_metres = n * normal + (wide_span + 1) * extra
    square_metres = (square_span + 1) * normal + overlap * extra
    return base * street_metres + (premium - base) * square_metres
