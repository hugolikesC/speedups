"""Rank help articles as a printer support conversation develops."""

from heapq import heappushpop, nlargest
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Match the opening topic and title terms, then add an article quality score.
    topic = pick(8)
    initial = tuple(50 * (pick(8) == topic) + pick(15) + pick(10) for _ in range(1800))
    scores = list(initial)
    batches = [()]  # Show useful suggestions before asking for details.
    # Printer series, paper type and test-page outcome, in conversation order.
    # Generic articles keep their score when the corresponding detail arrives.
    for choices, generic, bonus, penalty in ((6, 3, 18, 15), (4, 4, 8, 7), (5, 5, 12, 9)):
        answer = pick(choices)
        edits = []
        for article in range(len(scores)):
            tag = pick(choices + generic)
            if tag < choices:
                scores[article] += bonus if tag == answer else -penalty
                edits.append((article, scores[article]))
        batches.append(tuple(edits))
    return {"Printer support article suggestions": (initial, 3, tuple(batches))}


def _shortlist(scores, k):
    # Find high scores first. Equal scores are consecutive, so searches for
    # their IDs can resume just after the previous match.
    ids = []
    previous = None
    start = 0
    for value in nlargest(k, scores):
        index = scores.index(value, start if value == previous else 0)
        ids.append(index)
        previous, start = value, index + 1
    return tuple(ids)


class _Suggestions:
    __slots__ = ("scores", "k", "front")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.front = None

    def apply(self, batch):
        scores, k, old = self.scores, self.k, self.front
        if old is not None and not batch:
            return old[:k]

        if k > len(scores).bit_length():
            # Bound the cost of repeated index searches for larger displays.
            for i, value in batch:
                scores[i] = value
            ranked = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            self.front = tuple(ranked[:k])
            return self.front

        # Keep room for one alternate in case a displayed article falls.
        limit = min(len(scores), k + 1)
        if old is None:
            for i, value in batch:
                scores[i] = value
        else:
            # Compare (score, -ID). This floor is just below the previous
            # last retained article. No untouched outsider can beat it.
            last = old[-1]
            floor = (scores[last], -last - 1)
            best = [floor] * limit
            for i, value in batch:
                scores[i] = value
                if value >= best[0][0] and i not in old:
                    heappushpop(best, (value, -i))
            # Insert retained articles once, with their final scores.
            for i in old:
                heappushpop(best, (scores[i], -i))
            best.sort(reverse=True)
            if best[k - 1] > floor:
                self.front = tuple(-key[1] for key in best if key > floor)
                return self.front[:k]

        self.front = _shortlist(scores, limit)
        return self.front[:k]


def special(initial, k):
    return _Suggestions(initial, k)
