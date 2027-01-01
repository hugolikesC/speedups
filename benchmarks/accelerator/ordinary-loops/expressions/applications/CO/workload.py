"""Sum the quoted unit prices for a series of cut cable orders.

Each order is for one piece, a fixed number of centimetres longer than
the preceding piece. The supplier quotes a rate in cents per metre and
rounds each piece to the nearest cent, rounding half cents up. The answer
is the sum of those individually rounded prices in cents. At 50 cents per
metre, cuts of 101 and 103 cm cost 51 and 52 cents, for a total of 103.
"""

from random import Random


def generate(seed, n, h):
    """Choose a starting length, a positive increment and a cable rate."""
    rng = Random(seed)
    first_cm = rng.randint(25, 500)
    step_cm = rng.choice((2, 3, 5, 8, 10, 12, 15, 25))
    stop_cm = first_cm + n * step_cm
    cents_per_metre = rng.randint(45, 875)
    return first_cm, stop_cm, step_cm, cents_per_metre


def total(first_cm, stop_cm, step_cm, cents_per_metre):
    return sum(
        (length_cm * cents_per_metre + 50) // 100
        for length_cm in range(first_cm, stop_cm, step_cm)
    )


def check(first_cm, stop_cm, step_cm, cents_per_metre):
    """Advance the exact quote in hundredths of a cent and inspect the remainder."""
    quote = first_cm * cents_per_metre
    increment = step_cm * cents_per_metre
    length = first_cm
    result = 0
    while length < stop_cm:
        cents, fraction = divmod(quote, 100)
        if fraction >= 50:
            cents += 1
        result += cents
        quote += increment
        length += step_cm
    return result
