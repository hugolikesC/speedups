"""Multiline parameter lists, nested defaults and annotations across physical lines."""


def cases():
    prices = b"""# Charge per unit

def price(
    n: int,
    /,
    *,
    rate: int = (
        20 + 5  # handling
    ),
) -> int:
    sold = 0
    for i in range(n):
        sold += rate
    return sold

currency = "cents"
"""
    invoices = b"""def invoice_count(n):
    return n

def invoice(
    lines: tuple[
        tuple[int, int],
        ...,
    ] = (
        (3, 5),
        (2, 7),
    ),
) -> (
    int
):
    cost = 0
    for units, price in lines:
        cost += units * price
    return cost

def invoice_label():
    return "total"
"""
    limits = b"""# Inclusive lower bound and exclusive upper bound
def limits(n: int) -> tuple[
    int,
    int,
]:
    return 0, n

origin = 0
"""
    copied = b'''"""Example of a shorter signature.
def tally(
    n: int,
) -> int:
    return n
"""

def tally(
    n: int,
    step: int = (1 + 1),
) -> int:
    amount = 0
    for i in range(0, n, step):
        amount += i
    return amount
'''
    nested = b"""# A helper local to the enclosing function
def subtotal(n):
    def adjust(
        value: int,
        extra: int = (2 + 3),
    ) -> int:
        return value + extra
    return adjust(n)
"""
    offsets = (
        b"offset = 10\r\n"
        b"def running(\r\n"
        b"    n: (\r\n"
        b"        int  # 1) Number of items\r\n"
        b"    ),\r\n"
        b"    base: int = (3 * 4),\r\n"
        b") -> int:\r\n"
        b"    result = base\r\n"
        b"    for i in range(n):\r\n"
        b"        result += i\r\n"
        b"    return result"
    )
    return (
        (prices, 3, "price"),
        (prices, 4, "price"),
        (invoices, 4, "invoice"),
        (invoices, 1, "invoice"),
        (limits, 2, "limits"),
        (limits, 5, "limits"),
        (copied, 2, "tally"),
        (copied, 8, "tally"),
        (nested, 3, "adjust"),
        (offsets, 2, "running"),
    )
