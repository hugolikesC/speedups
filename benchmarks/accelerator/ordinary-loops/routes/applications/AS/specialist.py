"""Compute round-trip wheel travel by counting carries at each place."""


def total(n, base):
    """Sum twice the digit sum of each label below n.

    Starting at zero, each increment adds one notch to the digit sum
    before carries. Each carry removes base - 1 notches. At place p
    there have been x // p carries by label x. For n = q*p + r the
    sum of these counts is p*q*(q-1)//2 + q*r over all labels, so
    twice that sum is q*(2*n - (q+1)*p).
    """
    twice_n = 2 * n
    twice_carries = 0
    place = base
    while place < n:
        q = n // place
        twice_carries += q * (twice_n - (q + 1) * place)
        place *= base
    # The uncorrected round trip sums to n*(n-1), also zero at n=0,1.
    return n * (n - 1) - (base - 1) * twice_carries
