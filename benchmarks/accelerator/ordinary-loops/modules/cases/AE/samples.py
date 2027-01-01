"""Locate short names reused by adjacent definitions, examples and local helpers."""


def cases():
    adjacent = b"""def t(n):
    s = 0
    for i in range(n):
        s += i
    return s
def t(n):
    s = 1
    for i in range(n):
        s += i
    return s
def tt(n):
    s = 0
    for i in range(n):
        s += i * i
    return s
def t(n):
    s = 0
    for i in range(n):
        s += i + 1
    return s
def t(n):
    s = 0
    for i in range(n):
        s += 2 * i
    return s"""

    documented = b'''def p(n):
    return n + 1
def p(n):
    """Sum the first n squares.

An earlier definition counted pairs instead.

def p(n):
    return n * (n - 1) // 2
    """
    s = 0
    for i in range(n):
        s += i ** 2
    return s
def p(n):
    s = 0
    for i in range(n):
        s += i ** 3
    return s
'''

    nested = b"""def f(n):
    return 2 * n
def subtotal(n):
    def f(x):
        return x + 2
    return f(n) + n
def f(n):
    s = 0
    for i in range(n):
        s += 3 * i
    return s
""".replace(b"\n", b"\r\n")

    return (
        (adjacent, 1, "t"),
        (adjacent, 6, "t"),
        (adjacent, 11, "t"),  # Prefix of tt.
        (adjacent, 15, "t"),  # The line immediately before a match.
        (adjacent, 16, "t"),
        (adjacent, 21, "t"),
        (documented, 3, "p"),
        (documented, 8, "p"),  # Example in the docstring.
        (documented, 15, "p"),
        (nested, 3, "f"),  # The enclosing function has another name.
        (nested, 4, "f"),
        (nested, 7, "f"),
    )
