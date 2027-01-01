"""Sum nameplate revenue by counting the same punches along the other axis.

Adding one scrap gap to a strip makes each plate occupy one whole pitch.
The remaining calculation is a sum of floors. Each exchange below reduces
the divisor as in the Euclidean algorithm, regardless of the number of strips.
"""


def total(n, first_length, increment, gap, pitch, price):
    offset = first_length + gap
    plates = 0
    while n:
        # Remove whole pitches common to every strip and the whole pitches
        # added at every step. The latter contribute a triangular sum.
        base, offset = divmod(offset, pitch)
        plates += n * base
        if increment >= pitch:
            growth, increment = divmod(increment, pitch)
            plates += growth * n * (n - 1) // 2

        longest = offset + (n - 1) * increment
        if longest < pitch:
            break

        # The longest strip reaches k remaining punch positions. Count that
        # strip once at each. Going backwards from the last position, the
        # spare length at position j is remainder + j * pitch. Dividing it
        # by the increment counts the shorter strips that also reach it.
        k, offset = divmod(longest, pitch)
        plates += k
        n = k
        pitch, increment = increment, pitch

    return plates * price
