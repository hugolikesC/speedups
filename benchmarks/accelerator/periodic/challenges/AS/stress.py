"""Sixteen-field schedules with long rotations, tails and accumulated work."""


def _state(seed):
    return tuple(3 * seed + (-1)**i * (i + 1) * (i + seed) for i in range(16))


def _row(*terms, bias=0):
    values = [0] * 16
    for index, coefficient in terms:
        values[index] += coefficient
    return tuple(values) + (bias,)


def _gears():
    # Rotate deviations around different origins. Only the four-slot gear
    # reverses sign when crossing its boundary.
    centers = tuple(5 * i - 31 for i in range(16))
    rows = []
    for start, length in ((0, 4), (4, 5), (9, 7)):
        for k in range(length):
            i = start + k
            j = start + (k + 1) % length
            sign = -1 if i == 3 else 1
            rows.append(_row((j, sign), bias=centers[i] - sign * centers[j]))
    return tuple(rows)


def _hidden_image(x):
    # Subtracting the alternating sum undoes adding it to every coordinate.
    # The alternating sum of sixteen identical numbers vanishes.
    shift = sum(x[::2]) - sum(x[1::2])
    z = [v - shift for v in x]
    moved = []
    for start, length in ((0, 2), (2, 4), (6, 6)):
        block = z[start:start + length]
        moved.extend(block[1:])
        moved.append(-sum(block))  # The omitted coordinate closes a zero-sum ring.
    moved.extend(z[13:])
    moved.append(-z[12])
    shift = sum(moved[::2]) - sum(moved[1::2])
    return tuple(v + shift for v in moved)


def _hidden():
    columns = [_hidden_image(tuple(int(i == j) for i in range(16))) for j in range(16)]
    return tuple(row + (0,) for row in zip(*columns))


def _switches():
    copies = [_row((i, 1)) for i in range(16)]
    steps = []
    for i in range(15):
        rows = copies.copy()
        rows[i], rows[i + 1] = rows[i + 1], rows[i]
        steps.append(tuple(rows))
    copies[-1] = _row((15, -1), bias=53)
    steps.append(tuple(copies))
    return tuple(steps)


def _braid():
    # Swap the two banks, then rotate both and add the swapped banks.
    swap = tuple(_row(((i + 8) % 16, 1)) for i in range(16))
    top, bottom = [], []
    for i in range(8):
        j = (i + 1) % 8
        sign = -1 if i == 7 else 1
        top.append(_row((j, sign), (8 + j, sign)))
        bottom.append(_row((j, sign)))
    return swap, tuple(top + bottom)


def cases():
    """Yield exactly eight independent immutable fixtures."""
    initial = (-1_000_000,) + _state(1)[1:15] + (1_000_000,)
    wide = tuple(_row(((i + 1) % 16, -32768 if i == 15 else 32768))
                 for i in range(16))
    yield "wide", initial, (wide,), 255
    yield "gears", _state(2), (_gears(),), 223
    yield "hidden", _state(3), (_hidden(),), 247

    # Ten amplifying links feed into a signed six-slot cycle.
    chain = tuple(_row((i + 1, 2), bias=i - 4) for i in range(10))
    ring = tuple(_row((i + 1, 1)) for i in range(10, 15)) + (_row((10, -1), bias=17),)
    yield "funnel", _state(4), (chain + ring,), 173

    # A meter reads two points before the belt moves. Each lap adds seven.
    belt = tuple(_row((i + 1, 1)) for i in range(14)) + (_row((0, 1), bias=7),)
    meter = _row((0, 2), (6, -1), (15, 1), bias=3)
    yield "meter", _state(5), (belt + (meter,),), 253

    yield "switches", _state(6), _switches(), 255
    # The linear part returns to identity in sixteen days, the offsets do not.
    phases = tuple(
        tuple(_row(((i + 1) % 16, 1), bias=(day - 6) * (i - 5) + 3 * day - i)
              for i in range(16))
        for day in range(16)
    )
    yield "phase", _state(7), phases, 240
    yield "braid", _state(8), _braid(), 239
