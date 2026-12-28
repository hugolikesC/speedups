"""Recover a portable display's backlight setting from its light sensor log."""

from itertools import islice
from random import Random


_HOLD = 128
_RESUME = 129


def _table():
    held = bytes(range(128, 256))
    samples = tuple(
        bytes((level + target) // 2 for level in range(128)) + held
        for target in range(128)
    )
    return samples + (held + held, bytes(range(128)) * 2)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    histories = []
    for _ in range(32):
        light = destination = pick(128)
        held = pick(16) == 0
        initial = light + (128 if held else 0)
        log = bytearray()
        for _ in range(1536 + pick(768)):
            if pick(160) == 0:
                destination = pick(128)
            light += max(-3, min(3, destination - light))

            # A separate obstruction detector gates the brightness filter.
            if held:
                if pick(28) == 0:
                    log.append(_RESUME)
                    held = False
            elif pick(384) == 0:
                log.append(_HOLD)
                held = True

            target = pick(4) if held else light + pick(3) - pick(3)
            log.append(max(0, min(127, target)))
        histories.append((initial, bytes(log)))
    return {"Portable display backlight smoothing": (_table(), tuple(histories))}


def _prefix_level(table, initial, log, stop):
    state = initial
    for event in islice(log, stop):
        state = table[event][state]
    return state & 127


def _finish(table, initial, log):
    # No mode changes inside the last active interval. Repeated holds are safe.
    start = log.rfind(_RESUME) + 1
    if not start and initial >= 128:
        return initial
    stop = log.find(_HOLD, start)
    if stop < 0:
        mode, stop = 0, len(log)
    else:
        mode = 128

    if stop - start < 7:
        return mode + _prefix_level(table, initial, log, stop)

    # Seven halvings put the unknown incoming level into one carry bit.
    i = stop - 7
    a, b, c, d, e, f, g = log[i:stop]
    total = a + 2*b + 4*c + 8*d + 16*e + 32*f + 64*g
    level, remainder = divmod(total, 128)
    need = 128 - remainder

    # floor((old + target) / 2) >= need iff old >= 2*need - target.
    while 0 < need < 128 and i > start:
        i -= 1
        need = 2 * need - log[i]
    if need <= 0:
        return mode + level + 1
    if need >= 128:
        return mode + level
    incoming = _prefix_level(table, initial, log, start)
    return mode + level + (incoming >= need)


def special(label, table, histories):
    """Use the integer averaging rule for this application's table."""
    return tuple(_finish(table, initial, log) for initial, log in histories)
