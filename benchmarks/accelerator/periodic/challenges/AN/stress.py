"""Scalar affine schedules with different period maps and stopping phases."""


def _schedule(*rows):
    return tuple((row,) for row in rows)


def cases():
    yield "idle", (-1000000,), _schedule((0, 17), (-1, -9)), 0

    # Only the first of sixteen steps runs. The final reset is out of reach.
    tail = tuple((1, j - 8) for j in range(1, 15))
    yield "single", (-3,), _schedule((-1000000, 1000000), *tail, (0, 21)), 1

    # The two reflections compose to translation by negative thirteen.
    yield "drift", (5,), _schedule((-1, 9), (-1, -4)), 255

    # The tick count is even, but the number of complete reflections is odd.
    yield "reflect", (13,), _schedule((-1, 6), (1, -15)), 254

    yield "reset", (47,), _schedule((3, -7), (0, -11), (-2, 5), (1, -4)), 253

    # Only the first step of the first period leaves the initial value alone.
    yield "stall", (5,), _schedule((-4, 25), (2, -3)), 39

    # Every complete period restores the initial value. Its prefix moves it.
    yield "balanced", (2,), _schedule((2, 0), (3, -5), (1, -5)), 251

    yield "powers", (1000000,), _schedule((-32768, -1000000)), 255
