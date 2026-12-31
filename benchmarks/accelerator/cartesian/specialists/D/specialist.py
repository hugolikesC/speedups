"""Exact ink sum for the food-label formula, with no combination lists."""

# Restrict the shortcut to the supplied expression, including field positions.
_LABEL_COUNT = (
    "+",
    ("+", ("*", ("col", 2, 0), ("col", 2, 1)), ("col", 2, 2)),
    ("+", ("col", 2, 3), ("col", 3, 2)),
)
_PRINT_WIDTH = ("-", ("col", 0, 0), ("*", 2, ("col", 0, 2)))
_BODY_HEIGHT = (
    "-",
    ("-", ("col", 0, 1), ("*", 2, ("col", 0, 3))),
    ("+", ("col", 1, 0), ("col", 1, 3)),
)
_DENSITY = (
    "+",
    ("*", ("col", 1, 0), ("*", ("col", 1, 1), ("col", 3, 0))),
    ("*", _BODY_HEIGHT, ("*", ("col", 1, 2), ("col", 3, 1))),
)
_FORMULA = (
    "+",
    ("*", _LABEL_COUNT, ("*", _PRINT_WIDTH, _DENSITY)),
    ("*", ("col", 3, 3), 1_000_000),
)


def solve(tables, expr):
    if expr != _FORMULA:
        raise ValueError("expected the fixed food-label ink expression")
    formats, artwork, orders, settings = tables
    if not all(tables):
        return 0

    widths = areas = 0
    for width, height, side, end in formats:
        span = width - 2 * side
        widths += span
        areas += span * (height - 2 * end)

    header = coverage = excluded = 0
    for band, colour, black, reserve in artwork:
        header += band * colour
        coverage += black
        excluded += (band + reserve) * black

    # Sum both coverage-weighted areas across all format and artwork pairs.
    colour_area = widths * header
    black_area = areas * coverage - widths * excluded
    n_orders = len(orders)
    purge_scale = 1_000_000 * len(formats) * len(artwork) * n_orders
    if not colour_area and not black_area:
        return purge_scale * sum(row[3] for row in settings)

    labels = 0
    for cartons, packs, spares, samples in orders:
        labels += cartons * packs + spares + samples

    colour_use = black_use = purge_volume = 0
    for colour_rate, black_rate, startup, purge in settings:
        # Retain each setting's own startup count when applying both rates.
        impressions = labels + n_orders * startup
        colour_use += impressions * colour_rate
        black_use += impressions * black_rate
        purge_volume += purge

    return colour_area * colour_use + black_area * black_use + purge_scale * purge_volume
