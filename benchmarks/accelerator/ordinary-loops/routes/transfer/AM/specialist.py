"""Price decimal address signs in one pass over the places of the batch limit."""


def total(n, press_cents, click_cents):
    """Count presses and wheel clicks separately for addresses below n.

    A place of value p is printed on addresses p through n - 1. For clicks,
    missing places act like zeros. In each full block of 10p addresses the
    digits 0 through 9 each occur p times. The last block has p copies of
    each digit below the current digit of n, then a partial run of that digit.
    """
    presses = clicks = 0
    place = 1
    high = n
    tail = 0
    while place < n:
        presses += n - place
        high, digit = divmod(high, 10)
        # n = (10 * high + digit) * place + tail
        clicks += (45 * high + digit * (digit - 1) // 2) * place + digit * tail
        tail += digit * place
        place *= 10
    return presses * press_cents + clicks * click_cents
