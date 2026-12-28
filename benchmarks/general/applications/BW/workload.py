"""Rank rooms for cosmetic maintenance after daily turnover reports."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def inspection():
        if pick(100) < 45:
            return 0
        wear = 1 + pick(20)
        urgency = 10 * pick(3)
        return 4 * wear + urgency

    properties = 12
    rooms = 128
    initial = tuple(inspection() for _ in range(properties * rooms))
    batches = [()]  # Opening dispatch board.
    for _ in range(4):
        for day in range(7):
            changes = []
            for site in range(properties):
                turnover = 55 + pick(26) if day == 5 else 30 + pick(31)
                first = site * rooms
                for room in range(first, first + rooms):
                    if day == 6 or pick(100) < turnover:
                        changes.append((room, inspection()))
            batches.append(tuple(changes))
    return {'Room finish maintenance after checkout': (initial, 24, tuple(batches))}


def _leaders(scores, ceiling, k):
    """Find equal scores in increasing positional order, one tier at a time."""
    find = scores.find
    ids = []
    for tier in range(ceiling, -1, -1):
        room = find(tier)
        while room >= 0:
            ids.append(room)
            if len(ids) == k:
                return tuple(ids)
            room = find(tier, room + 1)


class _Board:
    __slots__ = ('scores', 'k', 'last')

    def __init__(self, initial, k):
        try:
            self.scores = bytearray(initial)
        except (ValueError, OverflowError):
            self.scores = list(initial)
        self.k = k
        self.last = None

    def apply(self, batch):
        if not batch and self.last is not None:
            return self.last

        scores = self.scores
        # Every unchanged room is bounded by the preceding winner's old score.
        ceiling = scores[self.last[0]] if self.last else max(scores)
        for room, value in batch:
            try:
                scores[room] = value
            except (ValueError, OverflowError):
                # Preserve writes already made in this batch on promotion.
                self.scores = scores = list(scores)
                scores[room] = value
            if value > ceiling:
                ceiling = value

        if type(scores) is bytearray:
            self.last = _leaders(scores, ceiling, self.k)
        else:
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            self.last = tuple(order[:self.k])
        return self.last


def special(initial, k):
    return _Board(initial, k)
