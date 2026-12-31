"""Retained matboard volume across a catalogue of double-matted frames."""

from random import Random


def generate(seed, n):
    """Choose a frame series and encode every compatible pair of openings."""
    rng = Random(seed)
    width, height = rng.choice(((90, 140), (100, 150), (120, 170), (145, 195)))
    pitch = rng.choice((2, 4, 6, 8, 10))
    reveal = rng.randint(2, 6)
    border = rng.randint(12, 35)
    top_mm = rng.randint(1, 3)
    lower_mm = rng.randint(1, 3)

    def area(axis, margin):
        extra = ("*", pitch, ("var", axis))
        return ("*", ("+", width + 2*margin, extra),
                ("+", height + 2*margin, extra))

    board = area(0, reveal + border)
    top_window = area(1, reveal)
    lower_window = area(2, 0)
    expr = ("+", ("*", top_mm, ("-", board, top_window)),
            ("*", lower_mm, ("-", board, lower_window)))
    return ((n,), (1, 1), (1, 0, 1)), expr


def direct(bounds, expr):
    """Visit every design, sharing the dimensions fixed by the outer choices."""
    sizes = bounds[0][0]
    if sizes == 0:
        return 0
    _, upper, lower = expr
    top_mm, lower_mm = upper[1], lower[1]
    combined_mm = top_mm + lower_mm
    board, top, bottom = upper[2][1], upper[2][2], lower[2][2]
    board_w, board_h = board[1][1], board[2][1]
    top_w, top_h = top[1][1], top[2][1]
    bottom_w, bottom_h = bottom[1][1], bottom[2][1]
    pitch = board[1][2][1]
    total = 0
    for i in range(sizes):
        offset = pitch * i
        stock = combined_mm * (board_w + offset) * (board_h + offset)
        for j in range(i + 1):
            offset = pitch * j
            remaining = stock - top_mm * (top_w + offset) * (top_h + offset)
            for k in range(j + 1):
                offset = pitch * k
                total += remaining - lower_mm * (bottom_w + offset) * (bottom_h + offset)
    return total
