"""Recover the incoming halftone carry for each row of a print tile."""

from random import Random


_LABEL = "Grayscale halftone carry at a print tile boundary"
_FULL = 15
_RESTART = 16


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # A black dot consumes fifteen units. A new clipped span starts centered.
    table = tuple(bytes((carry + tone) % _FULL for carry in range(_FULL))
                  for tone in range(_FULL + 1))
    table += (bytes([_FULL // 2]) * _FULL,)

    width = 1280 + 32 * pick(9)
    # Two cutouts in the print mask. Each has a left edge, width, top and bottom.
    holes = (
        (width // 5 + pick(55), 100 + pick(90), 7 + pick(5), 32 + pick(10)),
        (width // 2 + pick(85), 75 + pick(81), 24 + pick(7), 53 + pick(6)),
    )
    histories = []
    for y in range(64):
        initial = pick(_FULL)
        # A shaded ramp with grain from rounding to adjacent ink levels.
        row = bytes((_FULL * x + pick(width)) // width for x in range(width))
        events = bytearray()
        left = 0
        for x, length, top, bottom in holes:
            if top <= y < bottom:
                events.extend(row[left:x])
                events.append(_RESTART)
                left = x + length
        events.extend(row[left:])
        histories.append((initial, bytes(events)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Evaluate tails of this halftone table for arbitrary row histories."""
    modulus = len(table[0])
    centered = table[_RESTART][0]
    answers = []
    for carry, events in histories:
        last = events.rfind(_RESTART)
        if last >= 0:
            carry = centered
            events = events[last + 1:]
        # 256 is 1 modulo 15, so each byte contributes its unweighted value.
        residue = int.from_bytes(events, "little") % modulus
        answers.append((carry + residue) % modulus)
    return tuple(answers)
