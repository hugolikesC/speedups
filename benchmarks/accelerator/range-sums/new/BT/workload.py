"""Total area covered by two passes over a label proof series."""


def generate(seed, n):
    # Each format specifies label width, height and the two spot dimensions.
    formats = ((40, 25, 20, 10), (48, 32, 30, 12), (60, 40, 36, 18),
               (72, 45, 48, 24), (90, 50, 35, 30), (50, 50, 32, 32))
    stock, index = divmod(seed, len(formats))
    _, spacing = divmod(stock, 4)
    gap = 2 + spacing
    w, h, spot_w, spot_h = formats[index]
    bounds = ((n,), (n, 0), (1, 1, 0))

    # Positions count additional columns, rows and varnished columns.
    width = ("+", w, ("*", w + gap, ("var", 0)))
    height = ("+", h, ("*", h + gap, ("var", 1)))
    marks = ("*", ("+", ("var", 1), 1), ("+", ("var", 2), 1))
    expr = ("+", ("*", width, height), ("*", spot_w * spot_h, marks))
    return bounds, expr


def direct(bounds, expr):
    ((columns,), (rows, _), (extra, _, _)) = bounds
    _, background, varnish = expr
    _, width, height = background
    w, pitch_x = width[1], width[2][1]
    h, pitch_y = height[1], height[2][1]
    _, area, marks = varnish
    first_row, first_column = marks[1][2], marks[2][2]
    total = 0
    for i in range(columns):
        span = w + pitch_x * i
        variants = range(i + extra)
        for j in range(rows):
            flood = span * (h + pitch_y * j)
            stripe = area * (j + first_row)
            for k in variants:
                total += flood + stripe * (k + first_column)
    return total
