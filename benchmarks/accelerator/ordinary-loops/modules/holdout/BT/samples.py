"""Only the module function matches when two classes use the same method name.

Place the function between, after or before the classes. The longer files
put the extra comments on opposite sides of the requested definition.
"""


def cases():
    packs = (
        b"class TwinPack:\n"
        b"    def units(self, n):\n"
        b"        return 2 * n\n\n"
        b"def units(n):\n"
        b"    amount = 0\n"
        b"    for size in range(n):\n"
        b"        amount += size + 1\n"
        b"    return amount\n\n"
        b"class SixPack:\n"
        b"    def units(self, n):\n"
        b"        return 6 * n\n"
    )

    notes = b"# Rows are numbered from the front of the theatre.\n" * 100
    offset = notes.count(b"\n")
    seats = notes + (
        b"class Balcony:\n"
        b"    def seats(self, rows):\n"
        b"        return 12 * rows\n\n"
        b"class Stalls:\n"
        b"    def seats(self, rows):\n"
        b"        amount = 0\n"
        b"        for row in range(rows):\n"
        b"            amount += 16 + row\n"
        b"        return amount\n\n"
        b"# Include both sections in the inventory.\n"
        b"def seats(rows):\n"
        b"    amount = 0\n"
        b"    for row in range(rows):\n"
        b"        amount += 28 + row\n"
        b"    return amount"
    )

    marks = (
        b"def marks(n):\r\n"
        b"    result = 0\r\n"
        b"    for i in range(n):\r\n"
        b"        result += i * i\r\n"
        b"    return result\r\n"
        b"class Dots:\r\n"
        b"\tdef marks(self, n):\r\n"
        b"\t\treturn n\r\n"
        b"class Crosses:\r\n"
        b"\tdef marks(self, n):\r\n"
        b"\t\treturn n * 2\r\n"
    ) + b"# Mark counts exclude the edge guides.\r\n" * 120

    fares = (
        b"class Local:\n"
        b"    def fare(self, n): return 3 * n\n"
        b"class Express:\n"
        b"    def fare(self, n): return 5 * n\n"
        b"def fare(n):\n"
        b"    cost = 0\n"
        b"# Alternate local and express journeys.\n"
        b"    for leg in range(n):\n"
        b"        cost += 3 + 2 * (leg % 2)\n"
        b"    return cost\n"
    )
    return (
        (packs, 2, "units"),
        (packs, 5, "units"),
        (packs, 12, "units"),
        (seats, offset + 2, "seats"),
        (seats, offset + 6, "seats"),
        (seats, offset + 13, "seats"),
        (marks, 1, "marks"),
        (marks, 7, "marks"),
        (marks, 10, "marks"),
        (fares, 5, "fare"),
    )
