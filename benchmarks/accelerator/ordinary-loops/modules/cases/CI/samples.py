"""Locate multiline signatures with integer defaults, slashes and stars."""


def cases():
    positional = b"""unit = "cents"

def charge(
    n,
    step=2,
    /,
    offset=-1,
):
    amount = 0
    for i in range(n):
        amount += step * i + offset
    return amount

def charges(n):
    return 2 * n
"""
    keywords = b"""def subtotal(
    n=8,
    *,
    rate=25,  # cents per unit
    discount=3,
):
    return sum(i * (rate - discount) for i in range(n))

currency = "USD"
"""
    mixed = b"""def total_units(n):
    return n * 12

def total(
    n=12,
    /,

    *,  # Credits apply once per order.
    credit=5,
):
    amount = 0
    for i in range(n):
        amount += i
    return amount - credit
"""
    typed = b"""# Distances in metres
def distance(
    n: int,
    /,
    stride: int = (
        3
    ),
    *,
    start: int = -2,
) -> int:
    return sum(start + stride * i for i in range(n))
"""
    example = b'''"""Example of an older rate calculation.

def fees(
    n=3,
    /,
    *,
    rate=6,
):
    return n * rate
"""

def fees(
    n=4, /,
    *, rate=7,
):
    return sum(rate * i for i in range(n))
'''
    required = (
        b'# Packing rates\r\n\r\n'
        b'def cost(\r\n    n=6,\r\n    /,\r\n    *,\r\n'
        b'    packing=10,\r\n    rate,\r\n):\r\n'
        b'    return sum(rate * i + packing for i in range(n))'
    )
    nested = b"""def shipment(n):
    def cost(
        count=1,
        /,
        *,
        rate=8,
    ):
        return count * rate
    return cost(n)
"""
    return (
        (positional, 3, "charge"),
        (keywords, 1, "subtotal"),
        (mixed, 4, "total"),
        (typed, 2, "distance"),
        (example, 12, "fees"),
        (required, 3, "cost"),
        (positional, 3, "charges"),
        (mixed, 1, "total"),
        (typed, 4, "distance"),
        (example, 3, "fees"),
        (required, 6, "cost"),
        (nested, 2, "cost"),
    )
