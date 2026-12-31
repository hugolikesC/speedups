"""Fixed integer schedules with answers derived from scalar identities."""

from math import comb


def _turn(x, y, count):
    return ((x, y), (-y, x), (-x, -y), (y, -x))[count % 4]


def _answer(label, state, ticks):
    if label == "sourceflip":
        x, y = state
        q, r = divmod(ticks, 2)
        return x - 3 * y * ((q + r) % 2), -y if q % 2 else y

    if label == "targetflip":
        x, y = state
        q, r = divmod(ticks, 3)
        # Each pair of periods translates by (6, 12).
        x, y = x + 6 * (q // 2), y + 12 * (q // 2)
        if q % 2:
            x, y = x + 3, 4 * x - y
        if r:
            y -= 4 * x
        return x, -y if r == 2 else y

    if label == "upperedge":
        x, y = state
        q, r = divmod(ticks, 2)
        sign = -1 if q % 2 else 1
        return sign * (x - 32768 * (q + r) * y), sign * y

    if label == "loweredge":
        # The sum of the first t odd integers is t squared.
        return -2 * ticks * ticks, 1 + 2 * ticks

    if label == "mirroredsteps":
        x, y, z = state
        q, r = divmod(ticks, 2)
        sign = -1 if q % 2 else 1
        k = q + r
        return (
            sign * (x - 999983 * k * y + 999983 * 1000000 * comb(k, 2) * z),
            sign * (y - 1000000 * k * z),
            sign * z,
        )

    if label == "alternatingtotal":
        x, y, total = state
        q, r = divmod(ticks, 3)
        pairs = q // 2
        # The y values of two successive periods add to 13.
        total += pairs * (2 * x - 7 * y) - 91 * pairs * pairs
        x -= 91 * pairs
        if q % 2:
            x, y = x - 7 * y, 13 - y
            total += x
        if r:
            x -= 7 * y
        if r == 2:
            y = 13 - y
        return x, y, total

    if label == "widechain":
        # The j-th superdiagonal of a shift power vanishes for j >= 16.
        sign = -1 if ticks % 2 else 1
        coeffs = tuple(sign * comb(ticks, j) * (-1000000) ** j for j in range(16))
        return tuple(
            sum(c * v for c, v in zip(coeffs, state[i:])) for i in range(16)
        )

    if label == "roundtrip":
        x, y = state
        q, r = divmod(ticks, 16)
        # A full period rotates around (9, 2). Triples turn around zero.
        x, y = _turn(x - 9, y - 2, q)
        x, y = _turn(x + 9, y + 2, r // 3)
        if r % 3:
            x -= y
        if r % 3 == 2:
            y += x
        return x, y

    raise ValueError(label)


def cases():
    limit = 10**15
    shear = ((1, -1, 0), (0, 1, 0))
    cross = ((1, 0, 0), (1, 1, 0))
    translate = ((1, 0, 11), (0, 1, -7))
    chain = tuple(
        tuple(-1 if j == i else 1000000 if j == i + 1 else 0
              for j in range(16)) + (0,)
        for i in range(16)
    )
    inputs = (
        (
            "sourceflip", (4, 7),
            (
                ((1, -3, 0), (0, 1, 0)),
                ((1, 0, 0), (0, -1, 0)),
            ),
            2,
        ),
        (
            "targetflip", (-5, 9),
            (
                ((1, 0, 0), (-4, 1, 0)),
                ((1, 0, 0), (0, -1, 0)),
                ((1, 0, 3), (0, 1, 0)),
            ),
            8,
        ),
        (
            "upperedge", (-1, -1),
            (
                ((1, -32768, 0), (0, 1, 0)),
                ((-1, 0, 0), (0, -1, 0)),
            ),
            2**49,
        ),
        (
            "loweredge", (0, 1),
            (((1, -2, 0), (0, 1, 2)),),
            2**31,
        ),
        (
            "mirroredsteps", (12, 17, -1000000),
            (
                ((1, -999983, 0, 0), (0, 1, -1000000, 0), (0, 0, 1, 0)),
                ((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, -1, 0)),
            ),
            limit - 1,
        ),
        (
            "alternatingtotal", (21, -9, 6),
            (
                ((1, -7, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0)),
                ((1, 0, 0, 0), (0, -1, 0, 13), (0, 0, 1, 0)),
                ((1, 0, 0, 0), (0, 1, 0, 0), (1, 0, 1, 0)),
            ),
            limit,
        ),
        (
            "widechain", tuple((-1) ** j * (j + 1) for j in range(16)),
            (chain,), limit - 3,
        ),
        (
            "roundtrip", (28, -19),
            (shear, cross, shear) * 5 + (translate,), limit - 2,
        ),
    )
    return tuple(
        (label, state, steps, ticks, _answer(label, state, ticks))
        for label, state, steps, ticks in inputs
    )
