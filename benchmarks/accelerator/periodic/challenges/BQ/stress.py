"""Fully populated affine updates with controlled growth."""


def _coordinates(values, scale=1):
    # S(k) = I + k u v^T for u = (1, ..., d) and v = (2, ..., 2, 1-d).
    # Since v^T u = 0, S(k) has the integer inverse S(-k).
    dot = 2 * sum(values[:-1]) - (len(values) - 1) * values[-1]
    return tuple(x + i * scale * dot for i, x in enumerate(values, 1))


def _dense_step(offset, rotate):
    # Form columns of S(1) A S(-1) by changing each unit vector's coordinates.
    d = len(offset)
    columns = []
    for j in range(d):
        x = _coordinates(tuple(int(i == j) for i in range(d)), -1)
        if rotate:
            y = x[1:] + x[:1]
        else:
            y = tuple(a + b for a, b in zip(x, x[1:])) + x[-1:]
        columns.append(_coordinates(y))
    return tuple(row + (b,) for row, b in zip(zip(*columns), _coordinates(offset)))


def _changing_frames():
    # Each tick adds one in the underlying coordinates while the frame moves.
    scales = (0, 3, -2, 4, -3, 5, -4, 6, -5, 7, -6, 8, -7, 9, -8, 10, 0)
    schedule = []
    for before, after in zip(scales, scales[1:]):
        shift = _coordinates((1, 1, 1, 1), after)
        columns = tuple(_coordinates(unit, after - before) for unit in (
            (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
        schedule.append(tuple(row + (b,) for row, b in zip(zip(*columns), shift)))
    return tuple(schedule)


def cases():
    # Same linear part, different translation after two steps.
    bounce = ((2, 3, 3), (-1, -2, -3))
    drift = ((2, 3, 1), (-1, -2, 2))
    yield "bounce", (7, -4), (bounce,), 255
    yield "drift", (-11, 5), (drift,), 254

    # The two outer products have square zero and square equal to self.
    reset = ((1, 2, 1, 7), (-2, -4, -2, -3), (3, 6, 3, 8))
    project = ((2, 8, 2, 2), (-1, -4, -1, -5), (3, 12, 3, 4))
    yield "reset", (31, -7, 13), (reset,), 37
    yield "project", (5, 7, -3), (project,), 129

    # The linear part of a complete pair squares to negative identity.
    first = ((-7, 4, 5), (-12, 7, -3))
    second = ((-4, 3, -2), (-5, 4, 7))
    yield "seesaw", (3, -2), (first, second), 251

    # A rotation with a zero-sum displacement returns after 16 steps.
    shift = (2, -1) + (0,) * 13 + (-1,)
    yield "orbit", _coordinates(tuple(range(2, 18))), (_dense_step(shift, True),), 159

    # A chain of simultaneous partial sums produces a degree-twelve trajectory.
    ramp = _dense_step((0,) * 11 + (1,), False)
    yield "ramp", _coordinates((1,) * 12), (ramp,), 211

    yield "frames", (9, -2, 6, 1), _changing_frames(), 253
