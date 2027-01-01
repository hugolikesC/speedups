"""Locate price totals with multiline returns in short and long modules.

The requested line may instead be an expression, a quoted example or
a nested price rule. All prices are synthetic integer cents.
"""


def cases():
    cartons = (
        b'UNIT = "cents"\n\n'
        b"def cartons(n, cutoff):\n"
        b"    return sum(\n"
        b"        14 if i < cutoff else 9\n"
        b"        for i in range(n)\n"
        b"    )\n\n"
        b"DELIVERY = 40\n"
    )
    preface = (
        b"# Prices apply to one rental period at a time.\n" * 110
        + b"def rental_day(day):\n    return 12 + day\n\n"
    )
    rental = preface + (
        b"def rental(\n"
        b"    n, last_day,\n"
        b"):\n"
        b"    return (\n"
        b"        sum(\n"
        b"            i + 12 if i <= last_day else 20\n"
        b"            for i in range(n)\n"
        b"        )\n"
        b"    )\n\n"
        b"DEPOSIT = 150\n"
    )
    panels = (
        b"def panels(n, area_limit):\n"
        b"    return sum(\n"
        b"        60 if (i + 1)**2 > area_limit else 20\n"
        b"        for i in range(n)\n"
        b")\n\n"
        b"PACKING = 80\n"
        + b"# Panel widths are in whole centimetres.\n" * 125
    )
    guide = (
        b'EXAMPLE = """Earlier offer\n'
        b"def posters(n, free):\n"
        b"    return 12 * n\n"
        b'"""\n\n'
    )
    posters = guide + (
        b"def posters(n, free):\n"
        b"    return sum(\n"
        b"        0 if i == free else 12\n"
        b"# One position is complimentary.\n"
        b"        for i in range(n)\n"
        b"    )\n"
    )
    parcels = (
        b"# Discount the whole order once.\n"
        b"def parcels(n):\n"
        b"    cost = 0\n"
        b"    for i in range(n):\n"
        b"        cost += 50 if i < 6 else 42\n"
        b"    return (\n"
        b"        cost - 75\n"
        b"        if n >= 25\n"
        b"        else cost\n"
        b"    )"
    )
    prints = (
        b"def prints(n):\n"
        b"    return (25 if n > 0 else 0) + \\\n"
        b"        sum(8 if i < 10 else 6 for i in range(n))\n\n"
        b"def copies(n):\n    return n * 4\n"
    )
    nested = (
        b"def batch(n):\n"
        b"    def price(i):\n"
        b"        return (\n"
        b"            15 if i < 7 else 11\n"
        b"        )\n"
        b"    return sum(price(i) for i in range(n))\n"
    )
    rental_line = preface.count(b"\n") + 1
    return (
        (cartons, 3, "cartons"),
        (rental, rental_line, "rental"),
        (panels, 1, "panels"),
        (posters, 6, "posters"),
        (parcels, 2, "parcels"),
        (prints, 1, "prints"),
        (cartons, 4, "cartons"),
        (rental, rental_line, "rental_day"),
        (posters, 2, "posters"),
        (nested, 2, "price"),
    )
