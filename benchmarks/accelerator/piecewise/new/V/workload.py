"""Rental and installation costs for a set of temporary exhibition floors."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.randint(4, 9)
    depth = rng.randint(3, 8)
    panel = rng.randint(220, 350)
    rebate = rng.randint(10, 35)
    capacity = 4 * rng.randint(14, 26)
    edging = rng.randint(45, 75)
    extended = edging + rng.randint(5, 20)
    callout = rng.randint(1000, 3000)

    last = max(n - 1, 0)
    largest = (width + last) * (depth + last)
    minimum = (largest + 1) // 2
    area = ("*", ("+", width, "x"), ("+", depth, "x"))
    perimeter = ("+", 2 * (width + depth), ("*", 4, "x"))
    credit = ("if", ">=", 1, width + depth, width * depth - minimum, -rebate, 0)
    panels = ("*", area, ("+", panel, credit))
    edges = (
        "if", ">", 0, 4, 2 * (width + depth) - capacity,
        ("+", callout, ("*", extended, perimeter)),
        ("*", edging, perimeter),
    )
    return n, ("+", panels, edges)


def direct(n, expr):
    _, panels, edges = expr
    _, area, rates = panels
    _, (_, width, _), (_, depth, _) = area
    _, panel, credit = rates
    minimum = width * depth - credit[4]
    discounted = panel + credit[5]
    capacity = 2 * (width + depth) - edges[4]
    _, callout, (_, extended, _) = edges[5]
    edging = edges[6][1]
    total = 0
    for x in range(n):
        w, d = width + x, depth + x
        tiles = w * d
        rim = 2 * (w + d)
        total += tiles * (discounted if tiles >= minimum else panel)
        if rim > capacity:
            total += callout + extended * rim
        else:
            total += edging * rim
    return total
