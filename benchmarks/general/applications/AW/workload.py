"""Publish the qualifying field for a multi-course golf competition."""

from collections import defaultdict
from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def card(form):
        # Par minus net strokes, with round-to-round variation.
        return form + pick(7) + pick(7) + pick(7) - 9

    n = 2400 + pick(801)
    forms = tuple(pick(7) + pick(7) - 8 for _ in range(n))
    initial = tuple(map(card, forms))
    records = [[score] for score in initial]
    batches = []
    for _ in range(4):
        polls = [[] for _ in range(12)]
        for player, scores in enumerate(records):
            action = pick(1000)
            if action >= 330:
                continue
            old = max(scores)
            if action < 10:
                # Opening audit of a leading card. A previous card may take over.
                scores[scores.index(old)] += (-2, -1, 1, 2)[pick(4)]
                poll = pick(2)
            else:
                scores.append(card(forms[player]))
                source = pick(10)
                if source < 4:
                    poll = pick(2)       # delayed clubhouse uploads
                elif source == 4:
                    poll = 3 + pick(7)   # individual daytime submissions
                else:
                    poll = 10 + pick(2)  # closing uploads
            new = max(scores)
            if old != new:
                polls[poll].append((player, new))
        batches.extend(tuple(poll) for poll in polls)
    return {"Golf qualifying cut": (initial, 144, tuple(batches))}


class _Field:
    __slots__ = ("scores", "groups", "k", "answer", "cut")

    def __init__(self, initial, k):
        self.scores = list(initial)
        groups = self.groups = defaultdict(set)
        for player, score in enumerate(initial):
            groups[score].add(player)
        self.k = k
        self.answer = None
        self.cut = 0

    def apply(self, batch):
        if not batch and self.answer is not None:
            return self.answer

        scores, groups = self.scores, self.groups
        cut = self.cut
        refresh = self.answer is None
        for player, new in batch:
            old = scores[player]
            if old == new:
                continue
            members = groups[old]
            members.remove(player)
            if not members:
                del groups[old]
            groups[new].add(player)
            scores[player] = new
            if old >= cut or new >= cut:
                refresh = True

        if refresh:
            # Net scores have many ties. Only order IDs in the leading groups.
            field = []
            for score in sorted(groups, reverse=True):
                field.extend(sorted(groups[score]))
                if len(field) >= self.k:
                    self.cut = score
                    self.answer = tuple(field[:self.k])
                    break
        return self.answer


def special(initial, k):
    return _Field(initial, k)
