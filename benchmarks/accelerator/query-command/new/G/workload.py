"""Mass of exhibition sign backings across independent border and board samples."""

SOURCE = "sum(face[3] * (face[1] + reveal[0] + reveal[1]) * (face[2] + reveal[2] + reveal[3]) * board[3] for face in signs for reveal in borders for board in boards)"


def direct(data):
    signs = data["signs"]
    borders = data["borders"]
    boards = data["boards"]
    return sum(face[3] * (face[1] + reveal[0] + reveal[1]) * (face[2] + reveal[2] + reveal[3]) * board[3] for face in signs for reveal in borders for board in boards)


def generate(seed, n):
    """Build a sign schedule and two samples of equally weighted options."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 rows")
    state = seed % 4294967296

    def draw(bound):
        # Fixed integer recurrence and high bits keep the draws reproducible.
        nonlocal state
        state = (1664525 * state + 1013904223) % 4294967296
        return (state * bound) >> 32

    # Width, height and maximum copies of a design in each format.
    formats = ((148, 105, 8), (210, 148, 6), (297, 210, 4),
               (420, 297, 3), (594, 420, 2), (841, 594, 1))
    mix = (0, 0, 0, 1, 1, 1, 2, 2, 3, 4, 5)
    # Material family, thickness in mm and nominal grams per square metre.
    stocks = ((1, 3, 520), (1, 5, 760), (2, 3, 1350), (2, 5, 2200))
    edges = (6, 8, 8, 10, 10, 12, 15, 20, 25)
    signs = []
    borders = []
    boards = []
    for _ in range(n):
        code = mix[draw(len(mix))]
        width, height, copies = formats[code]
        if draw(3) == 0:
            width, height = height, width
        signs.append((code + 1, width, height, 1 + draw(copies)))

        # Most borders are symmetric. Some allow a deeper foot or a side tab.
        edge = edges[draw(len(edges))]
        tab = 12 if draw(6) == 0 else 0
        foot = 5 * draw(3)
        borders.append((edge + tab, edge, edge, edge + foot))

        family, thickness, nominal = stocks[draw(len(stocks))]
        tolerance = nominal // 25
        measured = nominal + draw(2 * tolerance + 1) - tolerance
        boards.append((family, thickness, nominal, measured))
    return {"signs": tuple(signs), "borders": tuple(borders), "boards": tuple(boards)}
