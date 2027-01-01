"""Count illuminated bin indicators by pairing complementary labels."""


def total(n, displays):
    """Count one face, then scale by the number of identical displays.

    For a highest label of width w, split at half = 2**(w-1).
    Each upper label half+j pairs with half-1-j below it. Their bits
    are complements in w places, so together they light w indicators.
    Removing the pairs leaves a shorter prefix of smaller bit width.
    Empty rows and the lone label zero both contribute nothing.
    """
    lit = 0
    while n > 1:
        width = (n - 1).bit_length()
        half = 1 << (width - 1)
        pairs = n - half
        lit += width * pairs
        n = half - pairs
    return lit * displays
