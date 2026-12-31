"""Eight one-table sums in which the same field occurs more than once."""


def cases():
    samples = ((1, 8, -3, 0), (1, 8, 3, 0), (1, 8, -3, 0), (2, 4, 0, 1))
    yield (
        "squares",
        "sum(reading[2] * reading[2] for reading in samples)",
        {"samples": samples},
        sum(reading[2] * reading[2] for reading in samples),
    )

    pairs = ((-3, 3, 0, 1), (3, -3, 0, 1), (-1, 1, 0, 2), (1, -1, 0, 2))
    yield (
        "differences",
        "sum((point[0] - point[1]) * (point[0] - point[1]) for point in pairs)",
        {"pairs": pairs},
        sum((point[0] - point[1]) * (point[0] - point[1]) for point in pairs),
    )

    trades = ((8, 2, 7, 1), (9, -2, 1, -1), (3, 4, 0, 3), (6, -1, 4, -3))
    yield (
        "weighted",
        "sum(item[1] * item[1] * item[3] for item in trades)",
        {"trades": trades},
        sum(item[1] * item[1] * item[3] for item in trades),
    )

    shifts = ((1000000, 1, 3, 0), (-1000000, 2, -4, 0), (0, 3, 3, 0), (4, 4, 0, 0))
    yield (
        "identity",
        "sum((step[0] + step[2]) * (step[0] - step[2]) - step[0] * step[0] + step[2] * step[2] for step in shifts)",
        {"shifts": shifts},
        sum((step[0] + step[2]) * (step[0] - step[2]) - step[0] * step[0]
            + step[2] * step[2] for step in shifts),
    )

    sensors = ((6, 1, 1, -4), (7, 1, 1, 0), (7, 2, 2, -1), (6, 2, 2, -5))
    yield (
        "offset",
        "sum((meter[3] - (-2)) * (meter[3] - (-2)) * (meter[3] - (-2)) for meter in sensors)",
        {"sensors": sensors},
        sum((meter[3] - (-2)) * (meter[3] - (-2)) * (meter[3] - (-2)) for meter in sensors),
    )

    matrices = ((1, 2, 2, 4), (1, 2, 3, 4), (1, -1, 1, 1), (-2, 3, 4, 1), (1, 2, 3, 4))
    yield (
        "determinants",
        "sum((cell[0] * cell[3] - cell[1] * cell[2]) * (cell[0] * cell[3] - cell[1] * cell[2]) for cell in matrices)",
        {"matrices": matrices},
        sum((cell[0] * cell[3] - cell[1] * cell[2])
            * (cell[0] * cell[3] - cell[1] * cell[2]) for cell in matrices),
    )

    levels = ((1, 1000000, 0, 0), (1, -1000000, 0, 0), (2, 1, 0, 1),
              (2, 0, 0, 1), (2, -1, 0, 1), (3, 2, 0, 0))
    yield (
        "sixfold",
        "sum((v[1] - 1) * (v[1] + 1) * (v[1] - 1) * (v[1] + 1) * (v[1] - 1) * (v[1] + 1) for v in levels)",
        {"levels": levels},
        sum((v[1] - 1) * (v[1] + 1) * (v[1] - 1) * (v[1] + 1)
            * (v[1] - 1) * (v[1] + 1) for v in levels),
    )

    frames = ()
    yield (
        "empty",
        "sum((frame[0] * frame[0] + 7) * (frame[1] - frame[1] + 2) for frame in frames)",
        {"frames": frames},
        sum((frame[0] * frame[0] + 7) * (frame[1] - frame[1] + 2) for frame in frames),
    )
