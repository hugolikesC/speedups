"""Bakery staffing invoices for the generated inclusive shift windows."""

from math import isqrt


def solve(n, expr):
    # The bakery generator guarantees 8 <= n <= 200000 and integer
    # endpoints in the order early < join < cutoff < leave.
    _, crew, price = expr
    _, _, _, b, c, full, core = crew
    _, _, _, e, f, premium, regular = price

    # Roots differ by the square root of each discriminant since the
    # leading coefficients are +1 for staffing and -1 for pricing.
    crew_span = isqrt(b*b - 4*c)
    premium_span = isqrt(e*e + 4*f)
    # b + crew_span = -2*join and e + premium_span = 2*cutoff.
    overlap = (b + crew_span + e + premium_span) // 2 + 1

    extra = full - core
    worker_slots = core*n + extra*(crew_span + 1)
    premium_slots = core*(premium_span + 1) + extra*overlap
    return regular*worker_slots + (premium - regular)*premium_slots
