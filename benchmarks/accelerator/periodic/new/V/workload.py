"""Playback of a rotating stamp cursor along a tile border."""

from itertools import cycle


def _move(dx, dy, turn):
    # Translate the guide and rotate the old cursor displacement about it.
    return (
        (0, -turn, 1, turn, 0, dx),
        (turn, 0, -turn, 1, 0, dy),
        (0, 0, 1, 0, 0, dx),
        (0, 0, 0, 1, 0, dy),
        (0, 0, 0, 0, 1, 1),
    )


def generate(seed, ticks):
    # Integer-only fixture generation with platform-independent draws.
    word = seed & 0xFFFFFFFF

    def draw(bits):
        nonlocal word
        word = (1664525 * word + 1013904223) & 0xFFFFFFFF
        return word >> (32 - bits)

    gx, gy = draw(10) - 512, draw(10) - 512
    u, v = 1 + draw(2), draw(3) - 4
    state = (gx + u, gy + v, gx, gy, draw(12))
    moves = []
    for _ in range(1 + draw(1) + draw(1)):
        height = 1 + draw(2)
        turn = 1 if draw(1) else -1
        for dy in (height, 0, -height):
            moves.append(_move(4 + draw(3), dy, turn))
    return state, tuple(moves), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    x, y, gx, gy, number = state
    u, v = x - gx, y - gy
    moves = cycle(schedule)
    for _ in range(ticks):
        step = next(moves)
        gx += step[2][-1]
        gy += step[3][-1]
        if step[1][0] == 1:
            u, v = -v, u
        else:
            u, v = v, -u
        number += 1
    return gx + u, gy + v, gx, gy, number
