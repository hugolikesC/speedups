"""Two fixed workloads whose only input is the unit price.

Both totals sum the cost of one job at each possible size. A small price
gives no indication of how many sizes the loop covers.
"""


def scan_cost(price):
    """Sum read credits for every stopping position in a one-terabyte file.

    Each search starts at byte zero and reads through the matching byte.
    The first matching byte can be at any of the trillion positions.
    """
    total = 0
    for position in range(1_000_000_000_000):
        total += (position + 1) * price
    return total


def print_quotes(price):
    """Sum quotes in cents for print runs from one to a million copies.

    Each quote includes a setup charge of 75 cents.
    """
    total = 0
    for copies in range(1, 1_000_001):
        total += copies * price + 75
    return total


def witnesses():
    # Pair the shortest search with the longest, then the next two, etc.
    # Each pair reads one more byte than the length of the file.
    bytes_read = 500_000_000_000 * 1_000_000_000_001

    # Copy k appears in every quote for at least k copies. These counts
    # run from a million down to one. Charge setup once per quote.
    copies = 1_000_000 * 1_000_001 // 2
    setup = 75 * 1_000_000
    return [
        (scan_cost, (1,), {}, bytes_read),
        (scan_cost, (), {"price": 2}, 2 * bytes_read),
        (scan_cost, (19,), {}, 19 * bytes_read),
        (print_quotes, (0,), {}, setup),
        (print_quotes, (3,), {}, setup + 3 * copies),
        (print_quotes, (), {"price": 11}, setup + 11 * copies),
    ]
