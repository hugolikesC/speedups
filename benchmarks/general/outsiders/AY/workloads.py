"""Frame boundary timestamps for independent edits of fixed-rate footage."""

from itertools import accumulate, cycle, islice
from math import gcd
from random import Random


def label():
    return ("Frame timestamps for a product demo and its shorter edits",
            "Opening frame durations and short filmstrips in a media bin")


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    # Frames and milliseconds per complete clock interval.
    rates = ((24, 1000), (25, 1000), (30, 1000), (30, 1001),
             (50, 1000), (60, 1000))

    def shoot(blocks):
        frames, ms = rates[pick(len(rates))]
        start = pick(3600000)
        return (start, start + blocks * ms, blocks * frames), frames

    clips, master, short, teaser = [], [], [], []
    for i in range(12 + pick(4)):
        clip, frames = shoot(2 + pick(3))
        clips.append(clip)
        count = clip[2]
        master.append((i, count + 1))
        if pick(4):
            # Either keep a shot intact or trim up to half its frames.
            trim = 0 if not pick(3) else 1 + pick(count // 2)
            short.append((i, count - trim + 1))
        if pick(3) == 0:
            teaser.append((i, frames + 1))

    # The importer needs both boundaries of frame zero for every take.
    # Expanded tiles additionally request a strip of three to eight frames.
    takes, opening, strips = [], [], []
    for i in range(80 + pick(25)):
        clip, _ = shoot(1 + pick(6))
        takes.append(clip)
        opening.append((i, 2))
        if pick(4) == 0:
            strips.append((i, 4 + pick(6)))

    return {"ordinary": ("line", tuple(clips), tuple(master + short + teaser)),
            "adverse": ("line", tuple(takes), tuple(opening + strips))}


def _clock(source, n, periods):
    first, last, span = source
    if n < 2:
        return (first,) * n
    delta = last - first
    if n == 2:
        return first, first + (delta + span // 2) // span

    step, remainder = divmod(delta, span)
    if not remainder:
        if not step:
            return (first,) * n
        return tuple(range(first, first + step * n, step))

    factor = gcd(remainder, span)
    period = span // factor
    if period >= n:
        half = span // 2
        return tuple(first + (j * delta + half) // span for j in range(n))

    # After one reduced period the rounded clock shifts by an integer.
    # Its successive differences therefore repeat, even for negative slopes.
    advance = delta // factor
    key = advance, period
    steps = periods.get(key)
    if steps is None:
        prev = 0
        increments = []
        for j in range(1, period + 1):
            here = (j * advance + period // 2) // period
            increments.append(here - prev)
            prev = here
        steps = periods[key] = tuple(increments)
    return tuple(accumulate(islice(cycle(steps), n - 1), initial=first))


def special(payload):
    operation, sources, requests = payload
    if operation != "line":
        raise ValueError(operation)
    lengths = [0] * len(sources)
    for i, n in requests:
        if n > lengths[i]:
            lengths[i] = n
    periods = {}
    clocks = [_clock(sources[i], n, periods) if n else ()
              for i, n in enumerate(lengths)]
    return tuple(clocks[i][:n] for i, n in requests)
