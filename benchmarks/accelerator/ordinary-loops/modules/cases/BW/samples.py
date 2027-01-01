"""Adjacent assignments mark both edges of a function without blank lines."""


def cases():
    basic = (
        b"width = 3\n"
        b"def total(n):\n"
        b"    cost = 0\n"
        b"    for i in range(n):\n"
        b"        cost += i\n"
        b"    return cost\n"
        b"height = 8\n"
    )
    labels = (
        b"label = 'pieces'\n"
        b"units = 9\n"
        b"def total_units(n):\n"
        b"    count = 0\n"
        b"    for i in range(n):\n"
        b"        count += 2 * i + 1\n"
        b"    return count\n"
        b"total_label='stock'"
    )
    repeated = (
        b"version = 1\n"
        b"def cost(n):\n"
        b"    return 3 * n\n"
        b"version = 2\n"
        b"def cost(n):\n"
        b"    amount = 7\n"
        b"    for i in range(n):\n"
        b"        amount += i * i\n"
        b"    return amount\n"
        b"minimum = 4\n"
    )
    wrapped = (
        b"row_count = 12\n"
        b"def row_sum(\n"
        b"    n, price\n"
        b"):\n"
        b"    charge = 0\n"
        b"    for i in range(n):\n"
        b"        charge += (\n"
        b"            price * (i + 1)\n"
        b"        )\n"
        b"    return charge\n"
        b"_limit = 24\n"
    )
    note = (
        b"example = '''Example calculation\n"
        b"def weight(n):\n"
        b"    return 2 * n\n"
        b"example_weight = 8\n"
        b"'''\n"
        b"batch = 5\n"
        b"def weight(n):\n"
        b"    value = 0\n"
        b"    for i in range(n):\n"
        b"        value += 3 * i\n"
        b"    return value\n"
        b"sample_weight = 12\n"
    )
    nested = (
        b"items = 10\n"
        b"def quote(n):\n"
        b"    base = 5\n"
        b"    def subtotal(k):\n"
        b"        return 2 * k\n"
        b"    fee = 3\n"
        b"    return base + fee + subtotal(n)\n"
        b"tax = 2\n"
    )
    return (
        (basic, 2, "total"),
        (labels, 3, "total_units"),
        (repeated, 2, "cost"),
        (repeated, 5, "cost"),
        (wrapped, 2, "row_sum"),
        (note, 7, "weight"),
        (nested, 2, "quote"),
        (basic, 1, "total"),
        (labels, 3, "total"),
        (repeated, 4, "cost"),
        (note, 2, "weight"),
        (nested, 4, "subtotal"),
    )
