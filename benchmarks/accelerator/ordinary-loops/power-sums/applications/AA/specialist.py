"""Value consecutive copper lots in millionths of a cent using the two endpoints.

At offset i the lot value is quadratic in i with leading coefficient increase.
The line through the first and last values lies above it by exactly
increase * i * (n - 1 - i). The two factors after increase count choices
of an earlier and a later lot. Summing them as a product counts every
triple once, at its middle lot, so the total correction is increase * C(n, 3).
The operation count stays fixed through 10**13 lots, with exact Python integers.
"""


def total(first_lot, stop, opening_cents, increase):
    n = stop - first_lot
    if n <= 0:
        return 0
    first_value = first_lot * opening_cents
    last_price = opening_cents + (n - 1) * increase
    last_value = (stop - 1) * last_price

    # The line sums to n times the average endpoint value. Combine the
    # fractions before one exact division. For one lot the correction vanishes.
    return n * (
        3 * (first_value + last_value) - increase * (n - 1) * (n - 2)
    ) // 6
