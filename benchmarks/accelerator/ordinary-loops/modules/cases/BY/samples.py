"""Locate multiline generator totals despite comments and misleading dedents."""


def cases():
    neighbors = b"""def total_cost(n):
    return 3 * n

def total(n):
    return sum(
        (i + 1) * (i + 2)  # two adjacent factors
        for i in range(n)
    )

def total_tax(n):
    return n + 5
"""
    hanging = b"""def squares(n):
    return sum(
        (i + 1)**2  # a ) here is just text
# The range still belongs to the generator.
        for i in range(
            n
        )
)
label = "squares"
"""
    filtered = b"""base = 3
def active(
    n,  # number of slots
    cutoff,
):
    return sum(
        (i + 1)
        for i in range(n)

        if (i + 1
            > cutoff)
    )"""
    example = b'''"""An earlier calculation was
def points(n):
    return sum(i for i in range(n))
"""

def points(n):
    return sum(
        (i + 1)**2
        for i in range(n)  # count from one
    )
'''
    nested = b"""def report(n):
    def weight(size):
        return sum(
            i * 2  # double the contribution
            for i in range(size)
        )
    return weight(n)

def weight(n):
    return sum(
        (i if i < 5 else -i)
        for i in range(n)
    )
"""
    wrapped = b"""# Costs for each ticket.
def fees(n):
    return (
        sum(
            (
                i * (i - 1)
                for i in range(n)
            )  # generator
        )  # sum
    )

currency = "cents"
"""
    return (
        (neighbors, 4, "total"),
        (neighbors, 1, "total"),
        (hanging, 1, "squares"),
        (hanging, 4, "squares"),
        (filtered, 2, "active"),
        (filtered, 3, "active"),
        (example, 2, "points"),
        (example, 6, "points"),
        (nested, 2, "weight"),
        (nested, 9, "weight"),
        (wrapped, 2, "fees"),
        (wrapped, 2, "fee"),
    )
