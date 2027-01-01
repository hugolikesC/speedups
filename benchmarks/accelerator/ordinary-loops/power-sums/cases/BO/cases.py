"""Check argument binding before summing powers at distant origins.

The default seventh moment cancels around its centre. Omitting one endpoint
or changing the centre breaks that symmetry. Duplicate arguments, misplaced
keywords and missing parameters must fail even when a range would be empty.
"""


def moment(first=999_999_999_999_615, /, stop=1_000_000_000_000_000,
           *, centre=999_999_999_999_807, scale=3):
    result = 0
    for tick in range(first, stop):
        offset = tick - centre
        cube = offset ** 3
        result += scale * offset * cube ** 2
    return result


def reverse(first, /, stop=-1_000_000_000_000_000, step=-2, *, centre):
    return sum(((tick - centre) ** 2) ** 3 for tick in range(first, stop, step))


def grid(x0, x1, /, y0, *, y1, weight=1):
    result = 0
    for x in range(x0, x1):
        for y in range(y0, y1):
            cube = (x + y) ** 3
            result += weight * (cube ** 2) ** 2
    return result


def span(first, /, count=385, *, centre):
    # A computed stop also tests the ordinary fallback.
    return sum((tick - centre) ** 3 for tick in range(first, first + count))


def cases():
    edge = 10**15
    low = edge - 385
    descending = -edge + 770
    corner = (edge - 19, edge, -edge)
    return [
        (moment, (), {}),
        (moment, (), {"stop": edge - 1}),
        (moment, (low - 1,), {"scale": -2, "centre": low}),
        (moment, (edge,), {}),
        (moment, (edge - 1, edge), {"centre": 0}),
        (moment, (low, edge), {"stop": edge - 1}),
        (moment, (), {"first": low}),
        (moment, (low, edge, low), {}),
        (reverse, (descending,), {"centre": -edge + 386}),
        (reverse, (descending,), {"centre": 0, "step": -1}),
        (reverse, (-edge,), {}),
        (reverse, (descending,), {"centre": 7, "step": 0}),
        # A duplicate step fails during binding, before range sees zero.
        (reverse, (descending, -edge, 0), {"step": -2, "centre": 7}),
        (grid, corner, {"y1": -edge + 21}),
        (grid, corner[:2], {"y1": -edge + 22, "weight": -5, "y0": -edge}),
        (grid, corner, {"y0": -edge, "y1": -edge + 21}),
        (grid, (edge, edge, -edge), {}),
        (span, (low,), {"centre": edge - 193}),
        (span, (low, 385), {"centre": low, "count": 384}),
        (span, (low - 1,), {"centre": low - 1, "count": 386}),
    ]
