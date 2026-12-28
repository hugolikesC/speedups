"""Small batches of results from an online points league."""

from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def draw(roster, count):
        # Partial Fisher-Yates shuffle, using only Random.random().
        for i in range(count):
            j = i + pick(len(roster) - i)
            roster[i], roster[j] = roster[j], roster[i]
        return roster[:count]

    points = (0, 0, 1, 3, 3)
    n = 4096 + pick(2049)
    initial = tuple(sum(points[pick(5)] for _ in range(12)) for _ in range(n))
    scores = list(initial)
    order = sorted(range(n), key=scores.__getitem__, reverse=True)
    contenders = order[:32]
    regulars = draw(order[32:], 96)

    requests = [()]
    players = []
    results = ((3, 0), (0, 3), (1, 1), (3, 0), (0, 3))
    for _ in range(79 + pick(17)):
        if pick(8) == 0:
            requests.append(())
            continue
        # Sometimes the same pairs play another round.
        if not players or pick(4):
            group = contenders if pick(3) == 0 else regulars
            players = draw(group, 2 + 2 * pick(4))
        batch = []
        for j in range(0, len(players), 2):
            a, b = players[j], players[j + 1]
            x, y = results[pick(5)]
            scores[a] += x
            scores[b] += y
            batch.extend(((a, scores[a]), (b, scores[b])))
        requests.append(tuple(batch))
    return {"league-table": ((initial, 10), requests)}


class _League:
    def __init__(self, spec):
        initial, self.k = spec
        self.scores = list(initial)
        self._rebuild()

    def _publish(self):
        self.front.sort()
        del self.front[self.k:]
        self.answer = tuple(i for _, i in self.front)

    def _rebuild(self):
        # Scan in increasing ID order. A later tie cannot beat the cutoff.
        front = self.front = []
        limit = 2 * self.k
        floor = -(10**12) - 1
        for i, score in enumerate(self.scores):
            if score > floor:
                front.append((-score, i))
                if len(front) == limit:
                    front.sort()
                    del front[self.k:]
                    floor = -front[-1][0]
        self._publish()

    def apply(self, request):
        if not request:
            return self.answer

        scores, front = self.scores, self.front
        neg, last = front[-1]
        floor = -neg
        changed = False
        # Compare both keys to the SAME pre-batch cutoff, even if it moves.
        for i, new in request:
            old = scores[i]
            if old == new:
                continue
            scores[i] = new
            if old > floor or (old == floor and i <= last):
                front.remove((-old, i))
                changed = True
            if new > floor or (new == floor and i <= last):
                front.append((-new, i))
                changed = True

        if changed:
            # Only a score decrease can leave too few qualifying players.
            if len(front) < self.k:
                self._rebuild()
            else:
                self._publish()
        return self.answer


def special(spec):
    return _League(spec)
