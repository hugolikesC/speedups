"""Rank print catalogue panels by the number of lines over budget."""

from bisect import bisect_left, insort
from collections import defaultdict
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def draft():
        category = pick(100)
        if category < 85:
            return -pick(6)
        if category < 98:
            return 1 + pick(3)
        return 4 + pick(7)

    # Six fixed text panels per page, two pages per spread.
    initial = tuple(draft() for _ in range(400 * 6))
    scores = list(initial)
    long_copy = [i for i, score in enumerate(initial) if score >= 4]
    batches = []
    for _ in range(56):
        action = pick(20)
        if action < 13:
            batch = ()
        elif action < 16 and long_copy:
            panel = long_copy.pop(pick(len(long_copy)))
            batch = ((panel, -pick(3)),)
        elif action < 19:
            batch = ((pick(len(scores)), pick(14) - 3),)
        else:
            start = 12 * pick(200)
            change = (-2, -1, 1, 2)[pick(4)]
            batch = tuple((i, scores[i] + change) for i in range(start, start + 12))
        for panel, score in batch:
            scores[panel] = score
        batches.append(batch)
    return {"Print catalogue text overflow": (initial, 24, tuple(batches))}


class _Board:
    __slots__ = ("scores", "k", "by_score", "answer")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.by_score = None
        self.answer = None

    def apply(self, batch):
        answer = self.answer
        if not batch and answer is not None:
            return answer

        scores = self.scores
        if answer is None or 16 * len(batch) > len(scores):
            # Build in ID order. A broad reflow would shift many list entries.
            for panel, new in batch:
                scores[panel] = new
            groups = defaultdict(list)
            for panel, score in enumerate(scores):
                groups[score].append(panel)
            self.by_score = groups
        else:
            groups = self.by_score
            last = answer[-1]
            cutoff = scores[last]
            refresh = False
            for panel, new in batch:
                old = scores[panel]
                if old == new:
                    continue
                # Compare both ranks with the boundary before this entire batch.
                higher = old if old > new else new
                if higher > cutoff or (higher == cutoff and panel <= last):
                    refresh = True
                ids = groups[old]
                ids.pop(bisect_left(ids, panel))
                if not ids:
                    del groups[old]
                insort(groups[new], panel)
                scores[panel] = new
            if not refresh:
                return answer

        leaders = []
        for score in sorted(groups, reverse=True):
            ids = groups[score]
            need = self.k - len(leaders)
            if len(ids) >= need:
                leaders.extend(ids[:need])
                break
            leaders.extend(ids)
        self.answer = tuple(leaders)
        return self.answer


def special(initial, k):
    return _Board(initial, k)
