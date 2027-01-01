"""Count ink dots by extending decimal prefixes from left to right.

For a bound q keep the ink on the positive case numbers below q and
the ink on q itself. Treat prefix zero as empty. The actual label 0
is printed once only when a nonempty batch starts at zero.
"""


def total(n, first, prices):
    if not n:
        return 0

    partial = [0]
    for dots in prices:
        partial.append(partial[-1] + dots)
    full = partial[10]
    zero = prices[0]

    def below(stop):
        digits = []
        while stop:
            stop, digit = divmod(stop, 10)
            digits.append(digit)
        q = ink = current = 0
        for d in reversed(digits):
            # Below 10*q+d, each prefix below q takes all ten endings.
            # Prefix q takes just endings 0 through d-1. Remove the
            # single zero label to keep only the positive numbers.
            ink = 10 * ink + q * full + d * current + partial[d] - zero
            current += prices[d]
            q = 10 * q + d
        return ink

    return below(first + n) - below(first) + (zero if first == 0 else 0)
