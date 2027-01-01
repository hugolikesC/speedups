"""A comment can start at column zero inside a function. Adjacent functions
can also choose different indentation without changing each other's suites.
"""


def cases():
    totals = (
        b"# Count the first n rows.\n"
        b"def total(n):  # plain column\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"# A note inside the loop, before the first statement.\n"
        b"        s += i\n"
        b"\t# A tab on a comment does not start another block.\n"
        b"    return s\n"
        b"\n"
        b"def total_squared(n):\n"
        b"\ts = 0\n"
        b"\tfor i in range(n):\n"
        b"        # This comment is aligned using spaces.\n"
        b"\t\ts += i * i\n"
        b"\treturn s\n"
        b"label = 'rows'\n"
    )
    nested = (
        b"def report(n):\n"
        b"\t# Keep this helper local.\n"
        b"\tdef subtotal(k):\n"
        b"\t\treturn k * (k - 1) // 2\n"
        b"\treturn subtotal(n)\n"
        b"# The standalone version follows.\n"
        b"def subtotal(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += i\n"
        b"    return s"
    )
    notes = (
        b'"""A sketch of a previous calculation.\n'
        b"def charge(n):\n"
        b"\treturn n * 2\n"
        b'"""\n'
        b"# def charge(n):\n"
        b"def charge(n):\n"
        b"    # Charge for complete pairs only.\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += i // 2\n"
        b"    return s\n"
    )
    gaps = (
        b"def offset(n):\r\n"
        b"    return n - 1\r\n"
        b"\r\n"
        b"def sum_even(n):\r\n"
        b"# Ignore odd positions.\r\n"
        b"\ts = 0\r\n"
        b"\tfor i in range(n):\r\n"
        b"\t\tif i % 2 == 0:\r\n"
        b"\t\t\ts += i\r\n"
        b"  \t  \r\n"
        b"\treturn s\r\n"
        b"# The next definition uses spaces.\r\n"
        b"def scale(n):\r\n"
        b"    return 3 * n\r\n"
    )
    return (
        (totals, 2, "total"),
        (totals, 10, "total_squared"),
        (totals, 10, "total"),
        (nested, 1, "report"),
        (nested, 3, "subtotal"),
        (nested, 7, "subtotal"),
        (notes, 2, "charge"),
        (notes, 5, "charge"),
        (notes, 6, "charge"),
        (gaps, 4, "sum_even"),
        (gaps, 10, "sum_even"),
        (gaps, 13, "scale"),
    )
