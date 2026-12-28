"""Supermarket shelf counters reporting how many full sleeves will fit."""

from operator import itemgetter
from random import Random


# Empty tray mass and nominal packet mass in grams, by counter profile.
_PROFILES = ((64, 40), (82, 55), (96, 74), (135, 92),
             (112, 104), (128, 119), (150, 132), (176, 153))
_SLOTS = 24
_SLEEVE = 6


def label():
    return "Supermarket shelf refill counters"


def score(item):
    """Estimate packets, rounding a half packet upwards."""
    tare, unit = _PROFILES[item >> 12]
    net = (item & 4095) - tare
    return max(0, (net + unit // 2) // unit)


def post(value):
    """Count only complete sleeves that fit in the remaining space."""
    return max(0, (_SLOTS - value) // _SLEEVE)


def special(payload):
    """Compile the refill bands once for this job and gather in display order."""
    _, frames = payload
    runs = []
    for tare, unit in _PROFILES:
        # The first nonempty reading permits three sleeves. Each successive
        # six-packet interval removes another sleeve from the recommendation.
        first = tare + unit - unit // 2
        span = _SLEEVE * unit
        runs.extend((b"\x04" * first, b"\x03" * span, b"\x02" * span,
                     b"\x01" * span, bytes(4096 - first - 3 * span)))
    table = b"".join(runs)
    answers = []
    previous = None
    for _, items in frames:
        if items == previous:
            answers.append(answers[-1])
        else:
            # A legal frame has at least eight indices, so this yields a tuple.
            answers.append(itemgetter(*items)(table))
            previous = items
    return tuple(answers)


def _draw(rng, bound):
    return int(rng.random() * bound)


def _bank(rng, length, profiles):
    # Eight neighboring trays carry packets with the same calibration.
    trays = []
    for i in range(length):
        if i % 8 == 0:
            profile = profiles[_draw(rng, len(profiles))]
        trays.append((profile, _draw(rng, _SLOTS + 1)))
    return trays


def _reading(rng, tray, moving):
    profile, count = tray
    tare, unit = _PROFILES[profile]
    net = count * unit
    radius = 2 + net // 40 if moving else 2
    grams = tare + net + _draw(rng, 2 * radius + 1) - radius
    return (profile << 12) | grams


def _change(rng, trays):
    i = _draw(rng, len(trays))
    profile, count = trays[i]
    if count == 0 or (count <= _SLOTS - _SLEEVE and not _draw(rng, 3)):
        count += _SLEEVE
    else:
        count -= 1 + _draw(rng, min(3, count))
    trays[i] = (profile, count)
    return i


def _ordinary(rng):
    trays = _bank(rng, 144, range(4))
    held = [_reading(rng, tray, False) for tray in trays]
    frames = []
    for visit in range(6):
        # Settled sensors hold their last reading until stock moves.
        for _ in range(5):
            if _draw(rng, 5) < 2:
                for _ in range(1 + _draw(rng, 4)):
                    i = _change(rng, trays)
                    held[i] = _reading(rng, trays[i], False)
            frames.append(((), tuple(held)))
        if visit < 5:
            # Brief checks of other product families interrupt the pinned aisle.
            for _ in range(1 + _draw(rng, 3)):
                length = (80, 128, 192, 224)[_draw(rng, 4)]
                other = _bank(rng, length, range(4, 8))
                frames.append(((), tuple(_reading(rng, t, False) for t in other)))
    return (), tuple(frames)


def _adverse(rng):
    banks = [_bank(rng, size, range(8)) for size in (96, 144, 176, 224)]
    frames = []
    # A restocking round rotates racks and takes a fresh sample from each tray.
    for _ in range(9):
        for trays in banks:
            for _ in range(len(trays) // 8):
                _change(rng, trays)
            frames.append(((), tuple(_reading(rng, t, True) for t in trays)))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _ordinary(rng), "adverse": _adverse(rng)}
