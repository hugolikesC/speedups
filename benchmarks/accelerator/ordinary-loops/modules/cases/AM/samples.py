"""Space-only lines between statements do not change the indentation level.

Include shallow and deep gaps, a blank target line, a name prefix and two
apparent definitions that are not top-level functions.
"""


def cases():
    simple = (
        b"def total(n):\n"
        b"    s = 0\n"
        b" \n"
        b"    for i in range(n):\n"
        b"        s += i\n"
        b"            \n"
        b"    return s\n"
        b"limit = 12\n"
    )
    adjacent = (
        b"def totals(n):\r\n"
        b"    return n + 1\r\n"
        b"  \r\n"
        b"def total(n):\r\n"
        b"    s = 3\r\n"
        b"        \r\n"
        b"    \r\n"
        b"    for i in range(n):\r\n"
        b"        s += i * i\r\n"
        b"  \r\n"
        b"    return s\r\n"
        b"def double(n):\r\n"
        b"    return 2 * n\r\n"
    )
    branches = (
        b"# Alternating prices\n"
        b"def balance(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        if i % 2:\n"
        b"            s += i\n"
        b"  \n"
        b"        else:\n"
        b"            s -= i\n"
        b"      \n"
        b"        s += 1\n"
        b"    return s"
    )
    continuation = (
        b"offset = 4\n"
        b"def cost(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += (i\n"
        b"   \n"
        b"              + 2)\n"
        b" \n"
        b"# Include the fixed cost\n"
        b"          \n"
        b"    return s + offset\n"
        b"tax = 5\n"
    )
    tabs = (
        b"def squares(n):\n"
        b"\tresult = 0\n"
        b"       \n"
        b"\tfor i in range(n):\n"
        b"\t\tresult += i ** 2\n"
        b" \n"
        b"\treturn result\n"
        b"unit = 'cells'\n"
    )
    example = (
        b'notes = """Earlier version\n'
        b"def amount(n):\n"
        b"    s = 1\n"
        b"  \n"
        b"    return s + n\n"
        b'"""\n'
        b"     \n"
        b"def amount(n):\n"
        b"    s = 0\n"
        b"      \n"
        b"    for i in range(n):\n"
        b"        s += i + 2\n"
        b"    return s\n"
    )
    local = (
        b"def outer(n):\n"
        b"    def total(k):\n"
        b"        s = k * k\n"
        b"   \n"
        b"        return s + 1\n"
        b"     \n"
        b"    return total(n)\n"
        b"unit = 'points'\n"
    )
    return (
        (simple, 1, "total"),
        (adjacent, 4, "total"),
        (branches, 2, "balance"),
        (continuation, 2, "cost"),
        (tabs, 1, "squares"),
        (example, 8, "amount"),
        (simple, 3, "total"),
        (adjacent, 1, "total"),
        (example, 2, "amount"),
        (local, 2, "total"),
    )
