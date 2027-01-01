"""Compute total cog energy by extending a prefix one digit at a time."""


def total(n, base, drag, spring):
    # Six times the work for the single digits 0 through t-1 is
    # t*(t-1)*(a+b*t), by the sums of integers and their squares.
    a = 3 * drag - spring
    b = 2 * spring
    if n <= base:
        return n * (n - 1) * (a + b * n) // 6

    cycle6 = base * (base - 1) * (a + b * base)
    digits = []
    while n:
        n, digit = divmod(n, base)
        digits.append(digit)

    # For a bound p*base+d, each prefix below p takes every last digit.
    # Prefix p takes only 0 through d-1. A leading zero costs nothing.
    prefix = energy = work6 = 0
    for digit in reversed(digits):
        work6 = (base * work6 + prefix * cycle6
                 + digit * (6 * energy + (digit - 1) * (a + b * digit)))
        energy += digit * (drag + spring * digit)
        prefix = base * prefix + digit
    return work6 // 6
