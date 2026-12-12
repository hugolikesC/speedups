"""Two scoreboards for a synthetic partnership trick-taking tournament."""

from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


def _labels(names):
    ordered = tuple(sorted(names))
    permute = None
    if ordered != names:
        positions = dict(zip(names, range(len(names))))
        permute = itemgetter(*(positions[k] for k in ordered))
    return tuple(map(encode_basestring_ascii, ordered)), permute


class _DealBoard:
    """Equal-width quoted labels and one integer from 0 to 9 per side."""

    def __init__(self, names):
        labels, self.permute = _labels(names)
        width = len(labels[0])
        if any(len(s) != width for s in labels):
            raise ValueError("Deal labels must have equal widths after JSON quoting")
        self.page = bytearray("[[" + ",0],[".join(labels) + ",0]]\n", "ascii")
        # The first zero follows [[, a quoted label and a comma. Each step
        # spans a digit, four punctuation bytes and one quoted label.
        self.scores = slice(width + 3, None, width + 5)
        self.digits = bytes.maketrans(bytes(range(10)), b"0123456789")

    def encode(self, values):
        if self.permute is not None:
            values = self.permute(values)
        self.page[self.scores] = bytes(values).translate(self.digits)
        return bytes(self.page)


class _Standings:
    """Display tokens are printable ASCII without double quotes or backslashes."""

    def __init__(self, names):
        labels, self.permute = _labels(names)
        parts = []
        for label in labels:
            prefix = '"],[' if parts else '[['
            parts.extend((prefix + label + ',"', ''))
        parts.append('"]]\n')
        self.parts = parts

    def encode(self, values):
        if self.permute is not None:
            values = self.permute(values)
        self.parts[1::2] = values
        return "".join(self.parts).encode("ascii")


def _ladder(clubs, records, last):
    def key(i):
        wins, draws, _ = records[i]
        return -(2 * wins + draws), -wins, clubs[i]

    display = []
    for i in sorted(range(len(clubs)), key=key):
        wins, draws, losses = records[i]
        points = 2 * wins + draws
        badge = f"{points} pt" if points == 1 else f"{points} pts"
        display.extend((clubs[i], last[i], badge, f"{wins}-{draws}-{losses}"))
    return tuple(display)


def cases(seed: int):
    rng = Random(seed)
    colours = ("Amber", "Blue", "Copper", "Gold", "Ivory", "Jade", "Red", "Silver")
    birds = ("Finches", "Kites", "Owls", "Rooks")
    clubs = tuple(f"{colour} {bird}" for colour in colours for bird in birds)
    count = len(clubs)
    tables = count // 2
    sides = tuple(f"table.{i:02d}.{side}" for i in range(1, tables + 1)
                  for side in ("ew", "ns"))
    places = tuple(f"rank.{i:02d}.{field}" for i in range(1, count + 1)
                   for field in ("club", "last", "points", "record"))

    # Hold one club fixed and rotate the remaining clubs between rounds.
    ring = list(range(count))
    strength = [int(17 * rng.random()) - 8 for _ in clubs]
    records = [[0, 0, 0] for _ in clubs]
    last = ["-"] * count
    deals = []
    ladder = [_ladder(clubs, records, last)]
    for turn in range(6):
        pairs = []
        for t in range(tables):
            a, b = ring[t], ring[-1 - t]
            pairs.append((b, a) if (t + turn) % 2 else (a, b))
        totals = [0] * tables
        for _ in range(8):
            # All tables play the same deal. Strength shifts the shared
            # east-west advantage for each of the nine tricks.
            base = 35 + int(31 * rng.random())
            scores = []
            for t, (ew, ns) in enumerate(pairs):
                chance = base + strength[ew] - strength[ns]
                taken = sum(rng.random() * 100 < chance for _ in range(9))
                scores.extend((taken, 9 - taken))
                totals[t] += taken
            deals.append(tuple(scores))

        # Results reach the scorer in a different order each round.
        order = list(range(tables))
        for i in range(tables - 1, 0, -1):
            j = int((i + 1) * rng.random())
            order[i], order[j] = order[j], order[i]
        for t in order:
            for club, tricks in zip(pairs[t], (totals[t], 72 - totals[t])):
                result = 0 if tricks > 36 else (1 if tricks == 36 else 2)
                records[club][result] += 1
                last[club] = f"{'WDL'[result]} {tricks}-{72 - tricks}"
            ladder.append(_ladder(clubs, records, last))
        ring.insert(1, ring.pop())

    return {"deal-board": (sides, deals, _DealBoard),
            "club-standings": (places, ladder, _Standings)}
