"""Reconstruct the active case size and open fill of a carton packer."""

from random import Random


_PACK, _DIVERT, _UNLOAD, _SIX, _TWELVE = 0, 1, 2, 3, 4
_LABEL = "Case packer mode and fill after a short line log"


def _controller():
    # Each mode has consecutive states starting at its empty case.
    modes = ((0, 6), (6, 12))
    packed = bytes(base + (fill + 1) % size
                   for base, size in modes for fill in range(size))
    empty = bytes(base for base, size in modes for _ in range(size))
    return packed, bytes(range(18)), empty, bytes(18), bytes([6]) * 18


def cases(seed):
    rng = Random(seed)
    histories = []
    for _ in range(120):
        base, size = (0, 6) if rng.random() < 0.5 else (6, 12)
        initial = base + int(rng.random() * size)
        log = bytearray()
        for _ in range(280 + int(rng.random() * 121)):
            draw = int(rng.random() * 10000)
            if draw < 9750:
                event = _PACK
            elif draw < 9970:
                event = _DIVERT
            elif draw < 9990:
                event = _UNLOAD
            else:
                event = _SIX if draw < 9995 else _TWELVE
            log.append(event)
        histories.append((initial, bytes(log)))
    return {_LABEL: (_controller(), tuple(histories))}


def special(label, table, histories):
    """Recover the final format, then count placements in the relevant suffix."""
    empty = table[_UNLOAD]
    small, large = table[_SIX][0], table[_TWELVE][0]
    answers = []
    for state, log in histories:
        # The index after the last selection is zero when there was none.
        start = log.rfind(_SIX) + 1
        later = log.rfind(_TWELVE, start) + 1
        if later:
            start, state = later, large
        elif start:
            state = small

        # Unloading clears only the fill. A full case also rolls over to zero.
        base = empty[state]
        cleared = log.rfind(_UNLOAD, start) + 1
        if cleared:
            start, state = cleared, base
        size = 6 if base == small else 12
        fill = state - base + log.count(_PACK, start)
        answers.append(base + fill % size)
    return tuple(answers)
