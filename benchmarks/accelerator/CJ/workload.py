"""Display interval charges from packed, synthetic home meter readings."""

from itertools import accumulate
from random import Random


# Exclusive end of band in quarter-hours and millionths of a credit per Wh.
_WORKDAY = ((28, 120), (40, 260), (69, 180), (83, 390), (92, 210), (96, 120))
_WEEKEND = ((32, 120), (84, 183), (96, 120))
_WH_MASK = (1 << 20) - 1
_WEEK = 7 * 96


def label():
    return "Home meter interval charges"


def score(item):
    """Price the measured Wh uniformly over the interval, to microcredits."""
    energy = item & _WH_MASK
    duration = ((item >> 20) & 63) + 1
    day, slot = divmod(item >> 26, 96)
    remaining = duration
    weight = 0
    while True:
        bands = _WORKDAY if day % 7 < 5 else _WEEKEND
        for end, rate in bands:
            if end <= slot:
                continue
            available = end - slot
            if remaining <= available:
                weight += remaining * rate
                return (energy * weight + duration // 2) // duration
            weight += available * rate
            remaining -= available
            slot = end
        day += 1
        slot = 0


def post(value):
    """Convert a nonnegative microcredit charge to the nearest cent."""
    return (value + 5000) // 10000


def special(payload):
    """Compile a weekly range sum and the exact two rounding steps."""
    _, frames = payload
    week = []
    for day in range(7):
        previous = 0
        for end, rate in (_WORKDAY if day < 5 else _WEEKEND):
            week.extend([rate] * (end - previous))
            previous = end
    # The last possible start may still need 63 slots in the next week.
    prefix = tuple(accumulate(week + week[:63], initial=0))
    rounding = tuple((d // 2 + 5000 * d, 10000 * d) for d in range(1, 65))

    replies = []
    for _, items in frames:
        cents = []
        for item in items:
            phase = (item >> 26) % _WEEK
            gap = (item >> 20) & 63
            weight = prefix[phase + gap + 1] - prefix[phase]
            bias, divisor = rounding[gap]
            cents.append(((item & _WH_MASK) * weight + bias) // divisor)
        replies.append(tuple(cents))
    return tuple(replies)


def _pack(start, duration, wh):
    return (start << 26) | ((duration - 1) << 20) | wh


def _daily(draw):
    """House meter and two measured circuits on a common half-hour grid."""
    first = 96 * draw(365)
    frames = []
    for day in range(35):
        items = []
        for slot in range(0, 96, 2):
            start = first + 96 * day + slot
            heating = draw(15)
            if (24 <= slot < 36 or 68 <= slot < 88) and draw(4):
                heating += 200 + draw(1300)
            outlets = 4 + draw(20)
            if 28 <= slot < 92:
                outlets += draw(170)
            main = heating + outlets + 45 + draw(95)
            for wh in (main, heating, outlets):
                items.append(_pack(start, 2, wh))
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def _archive(draw):
    """Rolling seven-day downloads of two independently sampled circuits."""
    first = draw(365 * 96)
    frames = []
    for number in range(32):
        start = first + number * _WEEK
        items = []
        for circuit in range(2):
            offset = 0
            # At most one delayed reading per circuit in a reporting week.
            delay = draw(_WEEK) if draw(4) == 0 else _WEEK
            while offset < _WEEK:
                if offset >= delay:
                    length = 17 + draw(48)
                    delay = _WEEK
                else:
                    length = 2 + draw(15)
                length = min(length, _WEEK - offset)
                average = draw(470) if circuit == 0 else 3 + draw(80)
                energy = length * average + draw(length)
                items.append(_pack(start + offset, length, energy))
                offset += length
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def cases(seed):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    return {"ordinary": _daily(draw), "adverse": _archive(draw)}
