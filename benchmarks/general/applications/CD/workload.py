"""Per-hole scoring totals from successive golf leaderboard exports."""

from random import Random


_PAR = (4, 5, 3, 4, 4, 3, 5, 4, 4, 4, 3, 4, 5, 4, 4, 3, 4, 5)
_HOLES = 18


def scan(data):
    """Return the byte length and (posted scores, total strokes) per hole."""
    totals = []
    for hole in range(_HOLES):
        column = data[hole::_HOLES]
        totals.append((len(column) - column.count(0), sum(column)))
    return len(data), tuple(totals)


def merge(a, b):
    length, left = a
    size, right = b
    # The first byte on the right continues the unfinished scorecard.
    shift = length % _HOLES
    if shift:
        right = right[-shift:] + right[:-shift]
    totals = tuple((n + m, x + y) for (n, x), (m, y) in zip(left, right))
    return length + size, totals


class _Leaderboard:
    def __init__(self):
        self.previous = None
        self.answer = None

    def apply(self, data):
        if data == self.previous:
            return self.answer
        totals = []
        for hole in range(_HOLES):
            scores = data[hole::_HOLES].translate(None, b'\x00')
            totals.append((len(scores), sum(scores)))
        self.previous = data
        self.answer = len(data), tuple(totals)
        return self.answer


def special():
    return _Leaderboard()


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Two groups of four start at each hole. Vary the order of group reports.
    groups = list(range(36))
    cards = [bytearray(_HOLES) for _ in range(144)]
    bias = [pick(26) - 10 for _ in cards]
    relative = [0] * len(cards)
    played = [0] * len(cards)
    snapshots = []
    for turn in range(_HOLES):
        for i in range(len(groups) - 1, 0, -1):
            j = pick(i + 1)
            groups[i], groups[j] = groups[j], groups[i]
        for report, group in enumerate(groups, 1):
            hole = (group // 2 + turn) % _HOLES
            for entry in range(4 * group, 4 * group + 4):
                draw = pick(100) + bias[entry]
                if draw < 3:
                    delta = -2
                elif draw < 18:
                    delta = -1
                elif draw < 63:
                    delta = 0
                elif draw < 86:
                    delta = 1
                elif draw < 97:
                    delta = 2
                else:
                    delta = 3
                cards[entry][hole] = _PAR[hole] + delta
                relative[entry] += delta
                played[entry] += 1

            if report % 12 == 0:
                order = sorted(range(len(cards)),
                               key=lambda k: (relative[k], -played[k], k))
                snapshots.append(b''.join(cards[k] for k in order))

    return {'Live golf leaderboard hole statistics': tuple(snapshots)}
