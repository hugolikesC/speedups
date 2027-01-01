"""Column-zero comments can separate lines in a suite or follow its last line.
Only the surrounding code determines where the top-level function ends.
"""


def cases():
    opening = (
        b"# Batch sizes\n"
        b"def total(n):\n"
        b"# Count the indices in the half-open interval [0, n).\n"
        b"    count = 0\n"
        b"    for i in range(n):\n"
        b"        count += 1\n"
        b"    return count\n"
        b"# Default batch\n"
        b"size = 8\n"
    )
    closing = (
        b"def subtotal(n):\n"
        b"    amount = 0\n"
        b"    for i in range(n):\n"
        b"        amount += i\n"
        b"\n"
        b"# Keep the last adjustment outside the loop.\n"
        b"    return amount + 2\n"
        b"#\n"
        b"# Totals including tax\n"
        b"def subtotal_tax(n):\n"
        b"    return 2 * n\n"
    )
    branch = (
        b"def balance(n):\n"
        b"    result = 0\n"
        b"    for i in range(n):\n"
        b"        if i % 2:\n"
        b"            result += i\n"
        b"# Even entries are refunds.\n"
        b"        else:\n"
        b"            result -= i\n"
        b"    return result\n"
        b"# End of ledger"
    )
    expression = (
        b"unit = 3\n\n"
        b"def cost(n):\n"
        b"    price = 0\n"
        b"    for i in range(n):\n"
        b"        price += (i\n"
        b"# Include the fixed charge.\n"
        b"                  + 4)\n"
        b"    return price\n"
        b"# Preview size\n"
        b"preview = 4\n"
    )
    windows = (
        b"def peak(n):\r\n    return n * n\r\n"
        b"# Totals by group\r\n"
        b"def total(n):\r\n"
        b"    result = 1\r\n"
        b"    for i in range(n):\r\n"
        b"# Each group has two rows.\r\n"
        b"        result += i * 2\r\n"
        b"    return result\r\n"
        b"# Notes\r\n"
        b"label = 'groups'\r\n"
    )
    example = (
        b'def notes():\n'
        b'    """An example from the manual.\n'
        b'# Single batch\n'
        b'def total(n):\n'
        b'    return n\n'
        b'"""\n'
        b'    return 1\n'
        b'# Full batches\n'
        b'def total(n):\n'
        b'    return n * (n + 1) // 2\n'
    )
    nested = (
        b"def packing(n):\n"
        b"# Count both sides of the box.\n"
        b"    def double(k):\n"
        b"        return k * 2\n"
        b"# Add the lid.\n"
        b"    return double(n) + 1\n"
        b"# Standard box\n"
        b"width = 5\n"
    )
    return (
        (opening, 2, "total"),
        (closing, 1, "subtotal"),
        (closing, 9, "subtotal_tax"),
        (closing, 10, "subtotal"),
        (branch, 1, "balance"),
        (expression, 3, "cost"),
        (windows, 4, "total"),
        (example, 1, "notes"),
        (example, 4, "total"),
        (example, 9, "total"),
        (nested, 1, "packing"),
        (nested, 3, "double"),
    )
