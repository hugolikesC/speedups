"""Inbound delivery signs for a rotating display and a loading dock wall."""
from json.encoder import encode_basestring_ascii as quote
from operator import itemgetter
from random import Random


class _Tokens(dict):
    """Store at most 256 scalar spellings, shared by every row of one sign."""

    def __missing__(self, value):
        if type(value) is str:
            token = quote(value)
        elif value is None:
            token = "null"
        else:
            token = str(value)
        if len(self) == 256:
            self.clear()
        self[value] = token
        return token


def _layout(names):
    labels = tuple(sorted(names))
    pick = None
    if labels != names:
        positions = {name: i for i, name in enumerate(names)}
        pick = itemgetter(*(positions[name] for name in labels))
    heads = tuple(("],[" if j else "[[") + quote(name) + ","
                  for j, name in enumerate(labels))
    return heads, pick


class _Panel:
    """Three lines with three cells each. Rebuild all lines at every rotation."""

    def __init__(self, names):
        self.heads, self.pick = _layout(names)
        self.tokens = _Tokens()

    def encode(self, values):
        if self.pick is not None:
            values = self.pick(values)
        a, b, c, d, e, f, g, h, i = values
        p, t = self.heads, self.tokens
        return (f"{p[0]}{t[a]}{p[1]}{t[b]}{p[2]}{t[c]}"
                f"{p[3]}{t[d]}{p[4]}{t[e]}{p[5]}{t[f]}"
                f"{p[6]}{t[g]}{p[7]}{t[h]}{p[8]}{t[i]}]]\n").encode("ascii")


class _Wall:
    """Keep the latest encoded block for each bank of six loading bays."""

    def __init__(self, names):
        heads, self.pick = _layout(names)
        self.blocks = []
        for start in range(0, len(heads), 18):
            span = slice(start, start + 18)
            fixed = heads[span]
            parts = [""] * (2 * len(fixed))
            parts[::2] = fixed
            self.blocks.append((span, parts))
        # The closing punctuation occupies one last even slot.
        self.blocks[-1][1].append("]]\n")
        self.lookup = _Tokens().__getitem__
        self.keys = [None] * len(self.blocks)
        self.pieces = [b""] * len(self.blocks)
        self.last = None

    def encode(self, values):
        if values == self.last:
            return self.reply
        ordered = values if self.pick is None else self.pick(values)
        keys, pieces, lookup = self.keys, self.pieces, self.lookup
        for j, (span, parts) in enumerate(self.blocks):
            group = ordered[span]
            if group != keys[j]:
                parts[1::2] = map(lookup, group)
                pieces[j] = "".join(parts).encode("ascii")
                keys[j] = group
        self.reply = b"".join(pieces)
        self.last = values
        return self.reply


def _row(trip, minute):
    place, arrival, resume, delayed = trip
    left = arrival - minute
    if minute < resume:
        return place, None, "HOLD"
    if left <= 0:
        return place, 0, "AT_DOCK"
    if left <= 5:
        return place, left, "DUE"
    return place, left, "DELAYED" if delayed else "EN_ROUTE"


def _sample(seed, bays, lines, scans, per_minute, prefix, writer):
    rng = Random(seed)
    places = [
        "Quai Nord", "Côte du Parc", "Moulin 4", "Cedar Hill", "L'Entrepôt",
        "Marché Central", "Pier 7 / East", "Verger Sud", "Île Blanche",
        'Express "B"', "Rue des Écoles", "Les Pins", "Grand Canal", "Beacon Yard",
        "Café de l’Est", "Canal West", "Meadow Park", "Pont Rouge", "Dépôt 12",
        "Hill & Lake", "Vieux-Port", "Bassin Est", "Bois-Franc", "Saint-Paul",
    ]
    rng.shuffle(places)
    names = tuple(f"{prefix}/{line:02d}/{field}" for line in range(1, lines + 1)
                  for field in ("location", "minutes", "status"))
    trips = [(places[i % len(places)], rng.randrange(0, 61), 0, False)
             for i in range(bays)]
    frames = []
    for tick in range(scans):
        minute = tick // per_minute
        if tick and tick % per_minute == 0:
            for i, (place, arrival, _, _) in enumerate(trips):
                if minute >= arrival + 3:
                    # The panel tracks fixed routes. The wall tracks physical bays.
                    if lines == bays:
                        place = rng.choice(places)
                    trips[i] = place, minute + rng.randrange(8, 61), 0, False

        if tick and rng.randrange(4):
            i = rng.randrange(bays)
            place, arrival, resume, _ = trips[i]
            if arrival > minute >= resume:
                if rng.randrange(8) == 0:
                    pause = rng.randrange(1, 5)
                    trips[i] = place, arrival + pause, minute + pause, True
                else:
                    change = rng.choice((-4, -2, -1, 1, 2, 5, 8))
                    trips[i] = place, max(minute + 1, arrival + change), 0, change > 0

        first = (tick * lines) % bays
        page = trips[first:first + lines]
        frames.append(tuple(v for trip in page for v in _row(trip, minute)))
    return names, frames, writer


def cases(seed: int) -> dict[str, tuple]:
    return {
        "route-carousel": _sample(seed, 18, 3, 160, 4, "line", _Panel),
        "dock-wall": _sample(seed, 60, 60, 144, 12, "bay", _Wall),
    }
