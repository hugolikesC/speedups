"""Poll a regional transit board for the trips with the largest predicted delays."""

from collections import defaultdict
from random import Random


_NAME = "Transit delay board with repeated polls"


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # A fixed monitoring window covers 24 trips on each of 60 routes.
    initial = []
    for _ in range(60):
        traffic = draw(5)
        if draw(10) == 0:
            traffic += 6 + draw(7)
        for _ in range(24):
            initial.append(traffic + draw(5) + draw(5) - 4)

    # Fifteen dispatch sectors report in rotation. A sector packet contains
    # every prediction for its four routes, including unchanged estimates.
    batches = []
    for sector in range(15):
        packet = []
        for route in range(4 * sector, 4 * sector + 4):
            shift = draw(7) - 3 if draw(5) == 0 else 0
            for trip in range(24 * route, 24 * route + 24):
                change = (-2, -1, 1, 2)[draw(4)] if draw(6) == 0 else 0
                packet.append((trip, initial[trip] + shift + change))
        batches.extend(((), (), (), tuple(packet)))

    return {_NAME: (tuple(initial), 12, tuple(batches))}


class _Board:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        groups = defaultdict(set)
        for trip, minutes in enumerate(initial):
            groups[minutes].add(trip)
        self.groups = groups
        self.reply = None

    def apply(self, batch):
        reply = self.reply
        if not batch and reply is not None:
            return reply
        scores = self.scores
        groups = self.groups
        if reply is not None:
            cutoff = scores[reply[-1]]

        for trip, minutes in batch:
            old = scores[trip]
            if old == minutes:
                continue
            members = groups[old]
            members.remove(trip)
            if not members:
                del groups[old]
            groups[minutes].add(trip)
            scores[trip] = minutes
            # Keep all groups current, even if the change is below the board.
            if reply is not None and (old >= cutoff or minutes >= cutoff):
                reply = None

        if reply is None:
            top = []
            for minutes in sorted(groups, reverse=True):
                top.extend(sorted(groups[minutes])[:self.k - len(top)])
                if len(top) == self.k:
                    break
            self.reply = reply = tuple(top)
        return reply


def special(initial, k):
    return _Board(initial, k)
