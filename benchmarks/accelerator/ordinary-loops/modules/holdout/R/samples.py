"""Locate totals with multiline positional-only and keyword-only parameters."""


def cases():
    heading = b"# Inventory quantities are recorded in whole cartons.\n" * 110
    stock = heading + b"""def cartons(
    days,
    initial,
    /,
    *,
    increase=2,
):
    count = 0
    for day in range(days):
        count += initial + day * increase
    return count

unit = "cartons"
"""
    stock_line = heading.count(b"\n") + 1

    postage = b"""def postage(
    letters: int,
    cents: int,
    /,  # Letter count and unit price
    *,
    fee: int = (
        20 + 5
    ),
) -> int:
    amount = 0
    for i in range(letters):
        amount += cents + fee
    return amount

def postage_due(n):
    return n * 2
""" + b"# Price adjustments apply to the next shipment.\n" * 105

    seats = b'''unit = "seats"

def capacity(
    rows,
    width=12,
    /,
    *,
    aisle=1,
):
    """Count usable seats."""
    return sum(width - aisle for row in range(rows))
'''

    paper = b"""def sheets(
    sets,
    pages,
    /,
    copies=2,
    *,
    spare=1,
):
    def subtotal(
        quantity,
        /,
        *,
        factor=2,
    ):
        return quantity * factor

    return subtotal(sets * pages, factor=copies) + spare
"""

    tickets = b"""# Values in cents.
def revenue(
    days,
    sold,
    /,
    *,
    price=15,
    rebate=3,
):
    amount = 0
    for day in range(days):
        amount += sold * (price - rebate)
    return amount
""".replace(b"\n", b"\r\n")

    return (
        (stock, stock_line, "cartons"),
        (stock, stock_line + 3, "cartons"),
        (postage, 1, "postage"),
        (postage, 1, "postage_due"),
        (seats, 3, "capacity"),
        (seats, 8, "capacity"),
        (paper, 1, "sheets"),
        (paper, 9, "subtotal"),
        (tickets, 2, "revenue"),
        (tickets, 2, "revenues"),
    )
