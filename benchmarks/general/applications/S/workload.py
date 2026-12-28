"""Rank square cover candidates as a photo catalog loads edit metadata."""

from heapq import nlargest
from random import Random


def _score(width, height, stars, rejected):
    short = min(width, height)
    retained = 100 * short // max(width, height)
    detail = min(40, short // 100)
    return 1000 * stars + retained + detail - 10000 * rejected


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    dimensions = ((6000, 4000), (5184, 3456), (4032, 3024), (3840, 2160), (3000, 3000))
    ratings = (0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 4, 4, 5)
    initial = []
    batches = [()]  # Show an initial contact sheet before sidecars arrive.
    for _ in range(3):
        native = dimensions[pick(len(dimensions))]
        changes = []
        for _ in range(180 + pick(121)):
            w, h = native if pick(5) else dimensions[pick(len(dimensions))]
            stars = ratings[pick(len(ratings))]
            photo = len(initial)
            original = _score(w, h, stars, 0)
            initial.append(original)
            if pick(5) < 2:
                action = pick(10)
                if action < 2:
                    revised = _score(w, h, stars, 1)
                elif action < 6:
                    revised = _score(w, h, 1 + pick(5), 0)
                else:
                    side = min(w, h) * (70 + pick(31)) // 100
                    revised = _score(side, side, stars, 0)
                if revised != original:
                    changes.append((photo, revised))
        batches.append(tuple(changes))
    return {"Photo library square cover shortlist": (tuple(initial), 12, tuple(batches))}


class _Shortlist:
    __slots__ = ("scores", "k", "limit", "members", "last", "answer")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.limit = min(len(initial), k + (k + 1) // 2)
        self.members = None

    def _publish(self, candidates):
        # IDs start in ascending order, so equal scores keep the smaller ID.
        ids = range(len(self.scores)) if candidates is None else sorted(candidates)
        score = self.scores.__getitem__
        if len(ids) > 8 * self.limit:
            winners = nlargest(self.limit, ids, key=score)
        else:
            winners = sorted(ids, key=score, reverse=True)[:self.limit]
        self.members = set(winners)
        self.last = winners[-1]
        self.answer = tuple(winners[:self.k])
        return self.answer

    def apply(self, batch):
        values = self.scores
        members = self.members
        if members is None or 2 * len(batch) >= len(values):
            for photo, score in batch:
                values[photo] = score
            return self._publish(None)
        if not batch:
            return self.answer

        last = self.last
        floor = values[last]
        changed = False
        for photo, score in batch:
            old = values[photo]
            values[photo] = score
            if old == score or (old < floor and score < floor):
                continue
            if score > floor or (score == floor and photo <= last):
                members.add(photo)
                changed = True
            elif photo in members:
                members.remove(photo)
                changed = True
        if not changed:
            return self.answer
        # Everyone outside the set is strictly below the previous cutoff.
        return self._publish(members if len(members) >= self.k else None)


def special(initial, k):
    """Create an independent online ranking for one import."""
    return _Shortlist(initial, k)
