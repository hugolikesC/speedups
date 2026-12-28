"""Standings for a virtual cycling league with corrected distance totals."""

from heapq import nlargest
from random import Random


_LABEL = "Cycling team distance standings"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    teams = 3000
    initial = tuple(80 + pick(320) + pick(320) for _ in range(teams))
    distances = list(initial)
    batches = [()]  # publish the opening standings
    for _ in range(3):
        upload = 12 + pick(6)
        for poll in range(18):
            bulk = poll == upload
            if bulk:
                participation = 0.35 + 0.30 * draw()
                clubs = [i for i in range(teams) if draw() < participation]
            else:
                clubs = []
                for _ in range(pick(13)):
                    i = pick(teams)
                    while i in clubs:
                        i = pick(teams)
                    clubs.append(i)
            changes = []
            for i in clubs:
                if bulk:
                    km = 30 + pick(111)
                else:
                    km = 1 + pick(36)
                    if pick(8) == 0:
                        km = -km  # remove a duplicate ride
                distances[i] = max(0, distances[i] + km)
                changes.append((i, distances[i]))
            batches.append(tuple(changes))
    return {_LABEL: (initial, 25, tuple(batches))}


class _Standings:
    __slots__ = ("scores", "k", "limit", "leaders", "answer")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.limit = min(2 * k, len(initial))
        self._select()

    def _select(self):
        self.leaders = nlargest(self.limit, range(len(self.scores)),
                                key=self.scores.__getitem__)
        self.answer = tuple(self.leaders[:self.k])

    def apply(self, batch):
        leaders = self.leaders
        scores = self.scores
        last = leaders[-1]
        floor = scores[last]
        affected = False
        # Compare both ranks with the same pre-batch boundary.
        for team, value in batch:
            old = scores[team]
            if old == value:
                continue
            scores[team] = value
            if old > floor or (old == floor and team <= last):
                affected = True
            elif value > floor or (value == floor and team <= last):
                leaders.append(team)
                affected = True
        if not affected:
            return self.answer

        # Sort by ID first so a stable score sort resolves ties correctly.
        leaders.sort()
        leaders.sort(key=scores.__getitem__, reverse=True)
        if len(leaders) < len(scores):
            # A demoted team might now trail an untracked team.
            while leaders:
                team = leaders[-1]
                value = scores[team]
                if value > floor or (value == floor and team <= last):
                    break
                leaders.pop()
        if len(leaders) < self.k:
            self._select()
        else:
            del leaders[self.limit:]
            self.answer = tuple(leaders[:self.k])
        return self.answer


def special(initial, k):
    return _Standings(initial, k)
