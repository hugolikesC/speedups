"""Whole-bank controller and trigger reports for an eight-track sequencer."""

from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


class _Bank:
    """Encode one fixed bank of eight unsigned MIDI control values."""

    def __init__(self, names, span=128):
        indices = list(range(8))
        order = sorted(indices, key=names.__getitem__)
        self.reorder = None if order == indices else itemgetter(*order)
        prefixes = []
        for slot, i in enumerate(order):
            lead = "[[" if slot == 0 else "],["
            label = encode_basestring_ascii(names[i])
            prefixes.append((lead + label + ",").encode("ascii"))
        self.prefix = tuple(prefixes)
        # Decimal ASCII tokens shared by all eight positions in this bank.
        self.token = tuple(map(str.encode, map(str, range(span))))

    def encode(self, values):
        if self.reorder is not None:
            values = self.reorder(values)
        a, b, c, d, e, f, g, h = values
        p1, p2, p3, p4, p5, p6, p7, p8 = self.prefix
        t = self.token
        return b"".join((
            p1, t[a], p2, t[b], p3, t[c], p4, t[d],
            p5, t[e], p6, t[f], p7, t[g], p8, t[h], b"]]\n",
        ))


class _Triggers(dict):
    """Encode each observed eight-bit step pattern once, at most 256 entries."""

    def __init__(self, names):
        super().__init__()
        self.bank = _Bank(names, 2)

    encode = dict.__getitem__

    def __missing__(self, values):
        reply = self.bank.encode(values)
        self[values] = reply
        return reply


def _motion(rng):
    # One triangle oscillator per track, with endpoints in the 7-bit range.
    lanes = []
    for half in (12, 18, 24, 24, 32, 36, 48, 72):
        phase = int(rng.random() * (2 * half))
        low = int(rng.random() * 24)
        high = 127 - int(rng.random() * 24)
        lanes.append((half, phase, low, high - low))

    frames = []
    for tick in range(2 * 4 * 24):
        frames.append(tuple(
            low + span * abs((tick + phase) % (2 * half) - half) // half
            for half, phase, low, span in lanes
        ))
    return frames


def _groove(rng):
    # Two intro bars and two four-bar phrases. Each bit starts a note.
    frames = []
    for bar in range(10):
        main = bar >= 2
        fill = bar in (5, 9)
        extra_kick = 10 if rng.random() < 0.5 else 11
        rim_step = (3, 7, 15)[int(rng.random() * 3)]
        for step in range(16):
            open_hat = main and step == 14 and not fill
            frames.append((
                int(step in (0, 8) or (main and step in (6, extra_kick))),
                int(main and step in (4, 12)),
                int(step % 2 == 0 and not open_hat),
                int(open_hat),
                int(bar >= 6 and step in (4, 12)),
                int(main and step == rim_step),
                int(fill and step >= 13),
                int(main and step % 4 == 1),
            ))
    return frames


def cases(seed: int):
    rng = Random(seed)
    names = tuple(f"T{i}" for i in range(1, 9))
    return {
        "filter-motion": (names, _motion(rng), _Bank),
        "drum-triggers": (names, _groove(rng), _Triggers),
    }
