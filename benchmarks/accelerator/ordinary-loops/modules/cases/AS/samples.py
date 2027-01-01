"""Locate functions across CRLF lines, including files ending mid-line."""


def cases():
    total = (
        b"def total(n):\r\n"
        b"    result = 0\r\n"
        b"    for i in range(n):\r\n"
        b"        result += i\r\n"
        b"    return result"
    )
    repeat = b"def total(n):\r\n    return n + 1\r\n\r\n" + total
    manual = (
        b'example = """Sample calculation\r\n'
        + total
        + b'\r\n"""\r\n\r\n'
        + total
    )
    middle = (
        b"# Amounts per tray\r\n"
        b"def subtotal(\r\n"
        b"    n,\r\n"
        b"):\r\n"
        b"    result = 0\r\n"
        b"\r\n"
        b"    # Include the tray itself.\r\n"
        b"    for i in range(n):\r\n"
        b"        result += (\r\n"
        b"            i + 1\r\n"
        b"        )\r\n"
        b"    return result\r\n"
        b"tray_count = 4"
    )
    nested = (
        b"def estimate(n):\r\n"
        b"    def total(k):\r\n"
        b"        return k * (k - 1) // 2\r\n"
        b"    return total(n)\r\n\r\n"
        + total
    )
    continued = (
        b"unit = 2\r\n"
        b"def charge(n):\r\n"
        b"    result = 0\r\n"
        b"    for i in range(n):\r\n"
        b"        result += i + " + b"\\" + b"\r\n"
        b"1\r\n"
        b"    return result\r\n"
        b"# End of price sheet"
    )
    return (
        (total, 1, "total"),
        (b"# Index sums\r\n\r\n" + total + b"\r\n", 3, "total"),
        (repeat, 4, "total"),
        (repeat, 3, "total"),
        (manual, 2, "total"),
        (manual, 9, "total"),
        (middle, 2, "subtotal"),
        (middle, 2, "total"),
        (nested, 2, "total"),
        (nested, 6, "total"),
        (continued, 2, "charge"),
        (total.replace(b"\r\n", b"\n"), 1, "total"),
    )
