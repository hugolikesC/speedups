"""Cost in cents to stamp a batch of decimal address signs.

The shop leaves plate zero blank and stamps addresses 1 through n - 1
without leading zeros. The type wheel returns to zero after each press.
Selecting digit d takes d forward clicks, so even an internal zero costs
one press but no clicks. The seed varies both parts of the shop's quote.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    press_cents = rng.randint(12, 35)
    click_cents = rng.randint(1, 4)
    return n, press_cents, click_cents


def total(n, press_cents, click_cents):
    result = 0
    for value in range(n):
        while value:
            digit = value % 10
            value //= 10
            result += press_cents + digit * click_cents
    return result


def check(n, press_cents, click_cents):
    # Tally each numeral from the printed addresses before pricing the batch.
    counts = [0] * 10
    for address in range(1, n):
        for character in str(address):
            counts[int(character)] += 1
    presses = sum(counts)
    clicks = sum(digit * count for digit, count in enumerate(counts))
    return presses * press_cents + clicks * click_cents
