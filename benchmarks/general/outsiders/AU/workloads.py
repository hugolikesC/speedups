"""Frame selection for independent preview windows on a fixed-refresh display."""

from math import gcd
from random import Random


def label():
    return ("Frame advances during 24 fps previews on a 60 Hz display",
            "Short edit previews at 24000/1001 fps on the same display")


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    def previews(rate, denominator, count, shortest, longest):
        scale = 60 * denominator
        requests = []
        for _ in range(count):
            # Seek to a refresh boundary in the first hour of the source.
            start = draw(60 * 3600)
            frame, phase = divmod(start * rate, scale)
            ticks = shortest + draw(longest - shortest + 1)
            requests.append((phase, ticks, frame))
        return "dither", scale, (rate,), tuple(requests)

    return {"ordinary": previews(24, 1, 24, 120, 480),
            "adverse": previews(24000, 1001, 36, 6, 36)}


def _period(step, length):
    # The reduced step visits each possible phase once per period.
    positions = [0] * length
    pattern = bytearray(length)
    phase = 0
    for i in range(length):
        positions[phase] = i
        phase += step
        if phase >= length:
            phase -= length
            pattern[i] = 1
    return positions, bytes(pattern)


def _variable(scale, schedule, requests):
    answers = []
    for phase, n, frame in requests:
        bits = bytearray()
        for _ in range(n):
            for rate in schedule:
                phase += rate
                advance = phase >= scale
                if advance:
                    phase -= scale
                bits.append(advance)
        answers.append((phase, frame + bits.count(1), bytes(bits)))
    return tuple(answers)


def special(payload):
    """Emit the phase, final frame counter and every advance bit in order."""
    kind, scale, schedule, requests = payload
    if kind != "dither":
        raise ValueError(kind)
    if len(schedule) != 1:
        return _variable(scale, schedule, requests)

    rate = schedule[0]
    unit = gcd(rate, scale)
    length = scale // unit
    positions = None
    answers = []
    for phase, n, frame in requests:
        count, final = divmod(phase + n * rate, scale)
        if positions is None and n >= length:
            positions, pattern = _period(rate // unit, length)
        if positions is None:
            short = bytearray()
            for _ in range(n):
                phase += rate
                advance = phase >= scale
                if advance:
                    phase -= scale
                short.append(advance)
            bits = bytes(short)
        else:
            offset = positions[phase // unit]
            end = offset + n
            copies = (end + length - 1) // length
            bits = (pattern * copies)[offset:end]
        answers.append((final, frame + count, bits))
    return tuple(answers)
