"""Distinguish module totals from names in nearby classes and nested blocks."""


def cases():
    pairs = (
        b"class Pairs:\n"
        b"    def total(self, n):\n"
        b"        return 2 * n\n"
    )
    boxes = (
        b"class Boxes:\n"
        b"    def total(self, n):\n"
        b"        if n > 0:\n"
        b"            return 6 * n\n"
        b"        return 0\n"
    )
    squares = (
        b"def total(n):\n"
        b"    area = 0\n"
        b"    for side in range(n):\n"
        b"        area += side * side\n"
        b"    return area\n"
    )
    stacked = (
        b"def total(n):\n"
        b"    count = 0\n"
        b"    for row in range(n):\n"
        b"        for column in range(row):\n"
        b"            if column < 4:\n"
        b"                count += row + column\n"
        b"    return count\n"
    )
    compact = pairs + squares + boxes
    before = b"# Packing estimates by container size.\n" * 120 + boxes + pairs
    last = before + stacked
    first = (
        stacked + pairs + boxes
        + b"# Space reserved for the next price list.\n" * 112
    )
    helper = (
        b"def estimate(n):\n"
        b"    if n > 1:\n"
        b"        def total(k):\n"
        b"            return k * (k + 1) // 2\n"
        b"        return total(n)\n"
        b"    return 0\n"
    )
    local = helper + boxes + squares
    inner_class = (
        b"class Rack:\n"
        b"    class Shelf:\n"
        b"        def total(self, n):\n"
        b"            return n + 1\n"
        b"    def total(self, n):\n"
        b"        return n * 3\n"
    )
    methods = inner_class + pairs
    return (
        (compact, 4, "total"),
        (compact, 2, "total"),
        (compact, 10, "total"),
        (last, before.count(b"\n") + 1, "total"),
        (first, 1, "total"),
        (first, stacked.count(b"\n") + 2, "total"),
        (local, 3, "total"),
        (local, (helper + boxes).count(b"\n") + 1, "total"),
        (methods, 3, "total"),
        (methods, 5, "total"),
    )
