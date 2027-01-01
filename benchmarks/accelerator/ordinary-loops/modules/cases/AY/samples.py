"""Function locations in classic CR files and files mixing CR, LF and CRLF."""


def cases():
    return (
        (
            b"# Weekly counts\r\rdef total(n):\r    s = 0\r"
            b"    for i in range(n):\r        s += i\r    return s\runit = 1\r",
            3, "total",
        ),
        (
            b"def squares(n):\r    s = 0\r    for i in range(n):\r"
            b"        s += i*i\r    return s\r\rdef next_day(i):\r    return i+1",
            1, "squares",
        ),
        (
            b"base = 4\rdef total_units(n):\r    return 4*n\r"
            b"def total(n):\r    return n + 1\r",
            2, "total",
        ),
        (
            b'caption = """Example\rdef count(n):\r    return n\r"""\r'
            b"def count(n):\r    return n + 2\r",
            2, "count",
        ),
        (
            b"# Current prices\runit = 5\r\n\ndef charge(n):\r    s = 0\n"
            b"    for i in range(n):\r\n        s += 5*i\r    return s\n"
            b"discount = 1\r",
            4, "charge",
        ),
        (
            b"label = 'bins'\r\ndef total(\r    n,\n):\r\n    s = 0\r"
            b"    for i in range(n):\n        s += (i +\r1)\r    return s",
            2, "total",
        ),
        (
            b"# Two lines of notes\r# above the function\ndef total(n):\r\n"
            b"    s = 0\n    for i in range(n):\n        s += i\n    return s\n",
            2, "total",
        ),
        (
            b"def report(n):\r\n    def subtotal(m):\r        return m*m\n"
            b"    return subtotal(n)\r\nlabel = 'report'\n",
            2, "subtotal",
        ),
        (
            b'def total(n):\n    """Sum the first n entries.\r\n'
            b'def example(n):\r    return n\n"""\r    s = 0\r\n'
            b'    for i in range(n):\r        s += 2*i\n    return s\r'
            b'def example(n):\n    return n+1\n',
            1, "total",
        ),
        (
            b"# Revised weights\n\rdef weights(n):\r\n    s = 0\n"
            b"    for i in range(n):\r        s += i + 3\r\n    return s",
            3, "weights",
        ),
        (
            b"scale = 3\r\ndef total(n):\n    s = 0\r\n"
            b"    for i in range(n):\n        s += 3*i\n    return s\r\n",
            3, "total",
        ),
        (
            b"def count(n):\r\n    return n\n\r\ndef total(n):\n    s = 0\r\n"
            b"    for i in range(n):\n        s -= i\r\n    return s\n",
            4, "total",
        ),
    )
