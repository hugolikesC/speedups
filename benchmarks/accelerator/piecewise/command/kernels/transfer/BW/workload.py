"""Count video pixel-frames rendered on a rotating venue directory."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    long, short = rng.choice(((1280, 720), (1920, 1080), (2560, 1440), (3840, 2160)))

    # The screen turns upright for the middle playlist. Both endpoints
    # are portrait frames. The two roots belong to the same orientation.
    first = rng.randint(1, n // 4)
    last = rng.randint(3 * n // 4, n - 2)
    width = ("if", "<=", 1, -first - last, first * last, short, long)
    height = ("if", "<=", 1, -first - last, first * last, long, short)

    # A schedule rail takes the right edge. A caption strip slides up
    # by a fixed number of pixels per frame until it reaches full height.
    change = rng.randint(n // 3, 2 * n // 3)
    rail = ("if", ">=", 0, 1, -change, rng.randrange(120, 265, 8), 0)
    frames = rng.randint(4, 12)
    speed = rng.randint(6, 10)
    caption = ("if", "<", 0, 1, -frames, ("*", speed, "x"), frames * speed)
    video = ("*", ("-", width, rail), ("-", height, caption))

    # The playlist clock keeps advancing while a static idle card replaces
    # the video. Count neither the card nor the surrounding interface.
    pause = rng.randint(n // 4 + 1, n // 2)
    resume = rng.randint(n // 2 + 1, 3 * n // 4)
    idle = ("if", "<=", 1, 1 - pause - resume, pause * (resume - 1), 0, video)
    return n, idle


def _dates(window):
    b, c = window[3], window[4]
    gap = isqrt(b * b - 4 * c)
    return (-b - gap) // 2, (-b + gap) // 2


def direct(n, expr):
    pause, final_idle = _dates(expr)
    _, horizontal, vertical = expr[6]
    _, width, rail = horizontal
    first, last = _dates(width)
    short, long = width[5], width[6]
    caption = vertical[2]
    frames, speed = -caption[4], caption[5][1]
    change, reserved = -rail[4], rail[5]
    total = 0
    for x in range(n):
        if pause <= x <= final_idle:
            continue
        w, h = (short, long) if first <= x <= last else (long, short)
        if x >= change:
            w -= reserved
        h -= speed * min(frames, x)
        total += w * h
    return total
