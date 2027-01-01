"""Pairs of adjacent definitions with aligned arguments and header comments."""


def cases():
    packing = b"# Each shipment uses the same packing schedule.\n" * 100 + (
        b"def boxes(n,      # deliveries\n"
        b"          start,  # boxes on the first delivery\n"
        b"          step):  # extra boxes per delivery\n"
        b"    count = 0\n"
        b"    for i in range(n):\n"
        b"        count += start + step * i\n"
        b"    return count\n"
        b"def boxes_due(n,      # deliveries\n"
        b"              rate):  # charge per box (in cents)\n"
        b"    amount = 0\n"
        b"    for i in range(n):\n"
        b"        amount += (i + 1) * rate\n"
        b"    return amount\n"
    )
    seats = (
        b"section = 'west'\n"
        b"def aisle(rows,       # rows in this section\n"
        b"          width=12):  # seats per row\n"
        b"    # The first row has no extra seat.\n"
        b"    seats = 0\n"
        b"    for i in range(rows):\n"
        b"        seats += width + i\n"
        b"    return seats\n"
        b"\n"
        b"def balcony(rows,   # upper rows\n"
        b"            width,  # full row width\n"
        b"            gap):   # spaces reserved for stairs\n"
        b"    seats = 0\n"
        b"    for i in range(rows):\n"
        b"        seats += width - gap\n"
        b"    return seats\n"
        b"level = 2\n"
    ) + b"# Allow for a central aisle in every seating plan.\n" * 96
    paint = (
        b"def panels(n,  # panel count\n"
        b"           w,  # uniform width\n"
        b"           h   # initial height\n"
        b"           ):  # total painted area\n"
        b"    area = 0\n"
        b"    for i in range(n):\n"
        b"        area += w * (h + i)\n"
        b"    return area\n"
        b"def trim(n,  # panel count\n"
        b"         w,  # width\n"
        b"         h): # height\n"
        b"    return 2 * n * (w + h)"
    )
    return (
        (packing, 101, "boxes"),
        (packing, 108, "boxes_due"),
        (seats, 2, "aisle"),
        (seats, 10, "balcony"),
        (paint, 1, "panels"),
        (paint, 9, "trim"),
        (packing, 108, "boxes"),
        (seats, 11, "balcony"),
        (paint, 4, "panels"),
        (paint, 1, "trim"),
    )
