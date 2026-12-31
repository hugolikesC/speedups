"""Exact counter schedules with independently derived endpoint formulas."""

from math import comb


def _blocks(*parts):
    """Place independent maps side by side with a common offset column."""
    width = sum(len(part) for part in parts)
    rows = ()
    start = 0
    for part in parts:
        end = start + len(part)
        rows += tuple((0,) * start + row[:-1] + (0,) * (width - end) + row[-1:]
                      for row in part)
        start = end
    return rows


def _crossed(t):
    state = (999999, 25, -999999, -9)
    x, u, y, v = state
    # The second step inverts the first on both interleaved pairs.
    schedule = (
        ((0, 0, 1, 0, 3), (0, 1, 0, 2, -1), (-1, 0, 0, 0, 4), (0, 0, 0, 1, -5)),
        ((0, 0, -1, 0, 4), (0, 1, 0, -2, -9), (1, 0, 0, 0, -3), (0, 0, 0, 1, 5)),
    )
    expected = (y + 3, u + 2 * v - 1, 4 - x, v - 5) if t % 2 else state
    return "crossed", state, schedule, t, expected


def _latch(t):
    state = (5, 7, -8, 9)
    schedule = (
        _blocks(((0, 1, 0), (1, 0, 0)), ((1, 0, 2), (-1, 1, 0))),
        _blocks(((1, 1, 0), (0, 0, 0)), ((1, 0, 3), (1, 1, 0))),
        _blocks(((1, 0, -4), (0, 1, 1)), ((1, 0, -5), (0, -1, 0))),
    )
    q, r = divmod(t, 3)
    x, y, z, c = state
    # One period gives (x+y-4, 1, z, -c-2).
    if q:
        x, y = x + y - 1 - 3 * q, 1
    if q % 2:
        c = -c - 2
    expected = ((x, y, z, c), (y, x, z + 2, c - z), (x + y, 0, z + 5, c + 2))[r]
    return "latch", state, schedule, t, expected


def _limits(t):
    state = (-1, 23, 0, -11)
    schedule = (_blocks(((1, 2, 16384), (0, -1, 0)),
                        ((1, -3, -16384), (0, -1, 0))),)
    # Alternating biases cancel in pairs, leaving opposite constant drifts.
    odd = t % 2
    sign = 1 - 2 * odd
    expected = (-1 + 16384 * t + 46 * odd, 23 * sign,
                -16384 * t + 33 * odd, -11 * sign)
    return "limits", state, schedule, t, expected


def _staircase(t):
    state = (-23, 0, 0)
    schedule = (((1, 1, 1, 0), (0, 1, 0, 1), (0, 0, -1, 1)),)
    # Sum the old counter and one extra unit on alternate steps.
    expected = (-23 + comb(t, 2) + t // 2, t, t % 2)
    return "staircase", state, schedule, t, expected


def _ladder(width, sign, first):
    return tuple(tuple(1 if j == i else sign if j == i - 1 else 0
                       for j in range(width)) + (first if i == 0 else 0,)
                 for i in range(width))


def _pascal(t):
    state = (0,) * 16
    schedule = (_blocks(_ladder(9, 1, 1), _ladder(7, -1, -2)),)
    expected = tuple(comb(t, j) for j in range(1, 10))
    expected += tuple((2 if j % 2 == 0 else -2) * comb(t, j) for j in range(1, 8))
    return "pascal", state, schedule, t, expected


def _phaseweights(t):
    state = (-11, 31, 23)
    schedule = tuple(_blocks(((1, 0, 1), (k, 1, 0)), ((-1, k),))
                     for k in range(1, 17))
    q, r = divmod(t, 16)
    level, area, flag = state
    # The phase weights sum to 136. Their zero-based first moment is 1360.
    area += q * (136 * level + 1360) + 16 * 136 * comb(q, 2)
    area += (level + 16 * q) * comb(r + 1, 2) + 2 * comb(r + 1, 3)
    flag += 8 * q + r // 2
    if r % 2:
        flag = r - flag
    return "phaseweights", state, schedule, t, (level + t, area, flag)


def _shears(t):
    scale = 1000000
    stride = 73788
    state = (((1 << 63) - 8) % stride, 7, -11)
    a = (1, 0, 0, 0)
    b = (0, 1, 0, 0)
    c = (0, 0, 1, 0)
    schedule = (
        ((1, scale, 0, 0), b, c),
        (a, b, (scale, 0, 1, 0)),
        (a, (0, 1, scale, 0), c),
        ((1, scale, 0, 0), b, c),
        ((1, -scale, 0, 0), b, c),
        (a, (0, 1, -scale, 0), c),
        (a, b, (-scale, 0, 1, 0)),
        ((1, -scale, 0, stride), (0, 1, 0, -13), (0, 0, 1, 7)),
    )
    # The four reverse operations remove every shear before translating.
    q, r = divmod(t, 8)
    x, y, z = state[0] + q * stride, state[1] - 13 * q, state[2] + 7 * q
    u = x + scale * y
    w = z + scale * u
    v = y + scale * w
    phases = ((x, y, z), (u, y, z), (u, y, w), (u, v, w), (u + scale * v, v, w))
    return "shears", state, schedule, t, phases[min(r, 8 - r)]


def _rings(t):
    groups = ((13, -6), (-4, 2, 11), (97, -25, 88, 13, -12))
    shifts = ((7, -7), (3, 2, -1), (9, -12, 17, -3, -20))
    state = ()
    parts = ()
    expected = ()
    for group, offsets in zip(groups, shifts):
        width = len(group)
        state += group
        parts += (tuple(tuple(int(j == (i + 1) % width) for j in range(width))
                        + (offsets[i],) for i in range(width)),)
        q, r = divmod(t, width)
        # Every complete turn contributes all offsets once to each field.
        doubled = offsets + offsets
        expected += tuple(group[(i + r) % width] + q * sum(offsets) + sum(doubled[i:i+r])
                          for i in range(width))
    return "rings", state, (_blocks(*parts),), t, expected


def _instances(ticks):
    return (_crossed(ticks[0]), _latch(ticks[1]), _limits(ticks[2]), _staircase(ticks[3]),
            _pascal(ticks[4]), _phaseweights(ticks[5]), _shears(ticks[6]), _rings(ticks[7]))


def cases():
    """Return the eight fixed controls in input order."""
    return _instances((1, 5, 1 << 49, 1 << 32, 10**15, 10**15 - 1,
                       8 * (((1 << 63) - 8) // 73788), 10**15 - 3))
