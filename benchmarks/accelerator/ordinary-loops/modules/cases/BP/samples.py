"""Test where a short function ends when statements share a physical line.

A semicolon can join statements in the same suite. A nearby helper, a
nested definition and a line of example text can also look like a target.
"""


def cases():
    inline = (
        b"def previous(n): return n - 1\n"
        b"def total(n): twice = n * (n - 1); return twice // 2\n"
        b"def total_tax(n): return n * 3\n"
    )
    compact = (
        b"def low(n):\n"
        b"    return n - 2\n\n"
        b"def cost(n): return 4 * n  # per panel\n"
        b"def high(n):\n"
        b"    return n + 2\n"
    )
    middle = (
        b"base = 3; step = 4\n"
        b"def points(n):\n"
        b"    score = 0; add = base\n"
        b"    for i in range(n): score += add; add += step\n"
        b"    return score\n"
        b"left = 8; right = 13\n"
    )
    mixed = (
        b"def unit(n): return n + 1\n"
        b'def fees(n): "Flat fee; no extras."; return 6 * n\n'
        b"def next_fee(n): return 6 * n + 6"
    )
    continued = (
        b"def lower(n): return 2 * n\n"
        b"def pairs(n): product = (n *\n"
        b"                         (n + 1)); return product // 2\n"
        b"def upper(n): return 4 * n\n"
    )
    adjacent = (
        b"def square(n): return n * n\r\n"
        b"def sum_to(n):\r\n"
        b"    amount = 0\r\n"
        b"    for i in range(n): amount += i\r\n"
        b"    amount += n; return amount\r\n"
        b"def cube(n): return n ** 3\r\n"
    )
    notes = (
        b'description = """Example formula\n'
        b"def balance(n): gross = 8 * n; return gross - n\n"
        b'End example."""\n'
        b"def balance(n):\n"
        b"    gross = 9 * n; return gross - n\n"
        b"def credit(n): return n\n"
    )
    nested = (
        b"def invoice(n):\n"
        b"    def discount(k): base = 6 * k; return base // 3\n"
        b"    return 10 * n - discount(n)\n"
        b"def discount(n): return n\n"
    )
    return (
        (inline, 2, "total"),
        (inline, 3, "total"),
        (compact, 4, "cost"),
        (middle, 2, "points"),
        (mixed, 2, "fees"),
        (mixed, 3, "next_fee"),
        (continued, 2, "pairs"),
        (continued, 3, "pairs"),
        (adjacent, 2, "sum_to"),
        (notes, 2, "balance"),
        (notes, 4, "balance"),
        (nested, 2, "discount"),
    )
