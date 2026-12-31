"""Exact controls for simultaneous chains and scheduled transfers."""

from math import comb, prod


_WEIGHTS = (-1_000_000, 3, -11, 999_983)
_CENTER = (2, 3, 5, 7, 11)
_DEPOSITS = tuple((-1) ** i * (i + 1) * 50_003 for i in range(16))


def _chain(d, bias):
    # All links read their starting values on the same tick.
    return tuple(
        tuple(int(j == i or j == i - 1) for j in range(d))
        + (bias if i == 0 else 0,)
        for i in range(d)
    )


def _link(target, weight):
    # Only this link is active on this tick.
    return tuple(
        tuple(
            weight if i == target and j == i - 1 else int(i == j)
            for j in range(5)
        ) + (0,)
        for i in range(5)
    )


def _centered(sign):
    return tuple(
        tuple(sign * int(j == i or j == i - 1) for j in range(5))
        + (x - sign * (x + (_CENTER[i - 1] if i else 0)),)
        for i, x in enumerate(_CENTER)
    )


def _ring(deposit):
    return tuple(
        tuple(int((j + 1) % 16 == i) for j in range(16))
        + (deposit if i == 0 else 0,)
        for i in range(16)
    )


def _answer(label, state, ticks):
    """Closed forms that can also be checked at each short prefix."""
    if label in ("onset", "ceiling"):
        bias = 7 if label == "onset" else 1
        return tuple(
            sum(comb(ticks, k) * state[i - k] for k in range(i + 1))
            + bias * comb(ticks, i + 1)
            for i in range(len(state))
        )

    if label in ("relay", "floor"):
        turns, tail = divmod(ticks, 4)
        # Every complete sweep takes one prefix sum of the previous vector.
        whole = tuple(
            state[i] + sum(
                comb(turns + k - 1, k) * state[i - k] for k in range(1, i + 1)
            )
            for i in range(5)
        )
        return tuple(sum(whole[:i + 1]) if i <= tail else whole[i] for i in range(5))

    if label == "backfill":
        turns, tail = divmod(ticks, 4)
        return tuple(
            sum(
                comb(turns + int(i >= 5 - tail), k)
                * prod(_WEIGHTS[i - k:i]) * state[i - k]
                for k in range(i + 1)
            )
            for i in range(5)
        )

    if label == "centered":
        sign = -1 if (ticks // 3) % 2 else 1
        return tuple(
            _CENTER[i] + sign * sum(
                comb(ticks, k) * (state[i - k] - _CENTER[i - k])
                for k in range(i + 1)
            )
            for i in range(5)
        )

    if label == "ring":
        turns, tail = divmod(ticks, 16)
        return tuple(
            state[i - tail] + turns * _DEPOSITS[15 - ((i - tail) % 16)]
            + (_DEPOSITS[tail - 1 - i] if i < tail else 0)
            for i in range(16)
        )

    if label == "rollback":
        tail = ticks % 8
        active = min(tail, 8 - tail)
        return tuple(
            sum(1_000_000 ** k * state[i - k] for k in range(i + 1))
            if i <= active else state[i]
            for i in range(5)
        )
    raise ValueError(label)


def cases():
    forward = tuple(_link(i, 1) for i in range(1, 5))
    reverse = tuple(_link(i, _WEIGHTS[i - 1]) for i in range(4, 0, -1))
    undo = tuple(_link(i, 1_000_000) for i in range(1, 5)) + tuple(
        _link(i, -1_000_000) for i in range(4, 0, -1)
    )
    examples = (
        ("onset", (8, -3, 1, 6, -1), (_chain(5, 7),), 5),
        ("relay", (2, -7, 12, 3, -2), forward, 7),
        ("ceiling", (2027, 5920, 7741, 5807), (_chain(4, 1),), 120_000),
        ("floor", (-1, -5161, -26697, -31146, -14403), forward, 468_495),
        ("backfill", (17, -2, 0, 21, -7), reverse, 10**15 - 1),
        ("centered", (13, 7, 3, -1, -8), (_centered(1), _centered(1), _centered(-1)), 10**15),
        ("ring", tuple(range(-8, 8)), tuple(_ring(x) for x in _DEPOSITS), 10**15 - 5),
        ("rollback", (999_999, 4, -13, 200, -37), undo, 10**15 - 3),
    )
    return tuple(
        (label, state, schedule, ticks, _answer(label, state, ticks))
        for label, state, schedule, ticks in examples
    )
