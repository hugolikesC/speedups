"""Exact integer controls for scheduled counter updates."""

from math import comb


def _row(d, source):
    return tuple(int(j == source) for j in range(d)) + (0,)


def _shear(i, amount):
    # Add amount times field i-1 to field i in a nine-field record.
    replacement = tuple(amount if j == i - 1 else int(j == i) for j in range(9))
    return tuple(replacement + (0,) if r == i else _row(9, r) for r in range(9))


def cases():
    swap_first = ((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0))
    swap_last = ((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0))

    # Three independent rotations and one reflected counter.
    order = (1, 2, 0, 4, 5, 6, 7, 3, 9, 10, 11, 12, 13, 14, 8)
    rotors = tuple(_row(16, j) for j in order) + ((0,) * 15 + (-1, 36),)

    # One pair of affine swaps shifts the two fields by opposite amounts.
    shifted = (
        ((0, 1, -12345), (1, 0, 12345)),
        ((0, 1, 20423), (1, 0, -20423)),
    )
    falling = ((1, 0, 0, 1), (-4, 0, 1, -2), (-4, 1, 0, -2))

    horizon = 10**15
    drift = ((0, 1, 0, 0, -27), (0, 0, 1, 0, -27),
             (1, 0, 0, 0, -27), (1, 0, 0, 1, 0))
    accumulated = 13 + 14 * (horizon // 3) + 8 - 27 * comb(horizon, 2)

    # Increment the first counter and add every old counter to its successor.
    levels = tuple(tuple(int(j == i or j == i - 1) for j in range(16))
                   + (int(i == 0),) for i in range(16))

    # Undo the eight shears in reverse, swapping two outputs on the last step.
    forward = tuple(_shear(i, -1_000_000) for i in range(1, 9))
    backward = tuple(_shear(i, 1_000_000) for i in range(8, 1, -1))
    finish = _shear(1, 1_000_000)
    schedule = forward + backward + ((finish[1], finish[0]) + finish[2:],)

    return (
        ("reflection", (1_000_000,), (((-1, -1_000_000),),), 1, (-2_000_000,)),
        ("swaps", (17, -29, 41), (swap_first, swap_last), 5, (17, 41, -29)),
        ("orbits", tuple(range(1, 17)), (rotors,), horizon - 3,
         (2, 3, 1, 6, 7, 8, 4, 5, 12, 13, 14, 15, 9, 10, 11, 20)),
        ("endpoints", (-1, 0), shifted, 2**49, (2**63 - 1, -(2**63))),
        ("oddexchange", (1, 4, 13), (falling,), 2**31 - 1,
         (2**31, -(2**63) + 15, -(2**63) + 6)),
        ("drift", (8, -5, 11, 13), (drift,), horizon,
         (-5 - 27 * horizon, 11 - 27 * horizon, 8 - 27 * horizon, accumulated)),
        ("levels", (0,) * 16, (levels,), horizon - 2,
         tuple(comb(horizon - 2, k) for k in range(1, 17))),
        ("reversal", (0, 1) + (0,) * 7, schedule, horizon - 8,
         tuple((-1_000_000)**i for i in range(9))),
    )
