"""Check the exact definition line and every digit of similar function names."""


def cases():
    extensions = b"""def total2(n):
    s = 0
    for i in range(n):
        s += i
    return s

def total20(n):
    s = 0
    for i in range(n):
        s += 2*i + 1
    return s
"""
    padded = b"""# The two bands have separate rates.
def band07(n):
    cents = 0
    for i in range(n):
        cents += 7 + i
    return cents

def band7(n):
    cents = 0
    for i in range(n):
        cents += 7 * i
    return cents"""

    notes = b'''"""Example of a previous counting rule.

def count1(n):
    return n + 1
"""

def count10(n):
    return 10 * n

def count1(n):
    items = 0
    for i in range(n):
        items += i * i
    return items
'''
    nested = b"""def area9(n):
    def area(side):
        return side * side

    return area(n)

def area(n):
    size = 0
    for i in range(n):
        size += i + 1
    return size
"""
    return (
        (extensions, 1, "total2"),
        (extensions, 7, "total20"),
        (extensions, 7, "total2"),
        (extensions, 1, "total20"),
        (padded, 8, "band7"),
        (padded, 2, "band7"),
        (padded, 2, "band07"),
        (notes, 3, "count1"),
        (notes, 10, "count1"),
        (notes, 7, "count1"),
        (nested, 2, "area"),
        (nested, 7, "area"),
    )
