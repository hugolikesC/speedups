"""Empty physical lines count both between statements and within a header.

A blank after a module assignment or inside a parameter list should never
move a requested definition to the next nonempty line.
"""


def cases():
    notes = b"# Column reserved for a daily subtotal.\n" * 144
    footer = b"# Space reserved for a batch number.\r\n" * 128
    return (
        (notes
         + b'heading = "Cartons"\n\n'
           b"def cartons(\n\n"
           b"    n,\n\n"
           b"    price=2,\n\n"
           b"):\n"
           b"    total = 0\n"
           b"    for i in range(n):\n"
           b"        total += price * (i + 1)\n"
           b"    return total\n"
           b"limit = 90\n\n", 144 + 3, "cartons"),

        (b"batch = 7\r\n\r\n\r\n"
         b"def rolls(\r\n"
         b"    count,\r\n\r\n"
         b"):\r\n"
         b"    length = 0\r\n"
         b"    for i in range(count):\r\n"
         b"        length += i + 4\r\n"
         b"    return length\r\n"
         b"stock = 40\r\n\r\n"
         + footer, 4, "rolls"),

        (notes
         + b"width = 8\n\nheight = 5\n\n"
           b"def area(\n"
           b"    rows,\n    \n"
           b"    columns,\n"
           b"):\n\n"
           b"    cells = 0\n"
           b"    for i in range(rows):\n"
           b"        cells += columns\n"
           b"    return cells\n\n"
           b"margin = 3\n\n"
         + b"# Reserved for the final layout.\n" * 100, 144 + 5, "area"),

        (b"capacity = (\n    6 + 2\n)\n\n\n"
         b"def seats(rows,\n\n"
         b"          extra=0):\n"
         b"    count = extra\n"
         b"    for row in range(rows):\n"
         b"        count += 10 + row\n"
         b"    return count", 6, "seats"),

        (b"def units(\n\n    n\n\n):\n"
         b"    count = 0\n"
         b"    for i in range(n):\n"
         b"        count += i\n"
         b"    return count\n"
         b"base = 12\n\n"
         b"def units_left(n):\n"
         b"    return 12 - n\n", 1, "units"),

        (b"fixed = 3\n\t\n"
         b"def meter(\n"
         b"    # Number of spans\n\n"
         b"    spans,\n\t\n"
         b"):\n"
         b"    result = 0\n"
         b"    for i in range(spans):\n"
         b"        result += 2 * i\n"
         b"    return result\n", 3, "meter"),

        (notes
         + b"start = 0\n\n"
           b"def fees(\n\n    n,\n):\n"
           b"    return 4 * n\n", 144 + 2, "fees"),

        (b"offset = 1\r\n\r\n"
         b"def loads(\r\n\r\n"
         b"    n,\r\n"
         b"):\r\n"
         b"    return n + 2\r\n", 4, "loads"),

        (b"rate = 8\n\n"
         b"def packs_left(\n\n    n,\n):\n"
         b"    return 20 - n\n"
         b"minimum = 2\n\n"
         b"def packs(n):\n"
         b"    return 2 * n\n", 3, "packs"),

        (b'guide = """Example\n'
         b"length = 4\n\n"
         b"def span(\n\n    n,\n):\n"
         b"    return 4 * n\n"
         b'"""\n\n'
         b"def span(n):\n"
         b"    return 5 * n\n", 4, "span"),
    )
