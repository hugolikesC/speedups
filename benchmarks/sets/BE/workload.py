"""Allocate a fixed number of slots by signed request credit."""

from random import Random


_BAND = 8
_PAD = 64


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    def outside():
        return _BAND + 1 + draw(8192)

    n = 6144 + 2 * draw(1025)
    k = 384 + draw(257)
    count = 24 + draw(13)
    steady = k - count

    # Pair requests in opposite ID quarters, with one ID per stratum.
    stride = n // (4 * count)
    pairs = []
    for j in range(count):
        a = j * stride + draw(stride)
        b = n - 1 - j * stride - draw(stride)
        pairs.append((a, b) if draw(2) else (b, a))

    paired = {i for pair in pairs for i in pair}
    pool = [i for i in range(n) if i not in paired]
    scores = [0] * n
    for j in range(steady):
        r = j + draw(len(pool) - j)
        pool[j], pool[r] = pool[r], pool[j]
        scores[pool[j]] = outside()
    for i in pool[steady:]:
        scores[i] = -outside()
    for a, b in pairs:
        margin = 1 + draw(5)
        scores[a], scores[b] = -margin, margin

    requests = []
    for cycle in range(6 + draw(2)):
        requests.append(())
        base = (-3, 0, 3)[cycle % 3]
        focus = draw(count)
        for step in range(10 + draw(3)):
            # Reprice all pairs at the start of a cycle. Then alternate
            # the lead of one busy pair, plus a varying number of others.
            width = count if step == 0 else 1 + draw(5)
            batch = []
            for offset in range(width):
                j = (focus + offset) % count
                a, b = pairs[j]
                if offset == 0:
                    margin = 1 + draw(5)
                elif step == 0 and offset == 1:
                    margin = 0  # a tie split exactly at the last slot
                else:
                    margin = draw(6)
                batch.extend(((a, base + margin), (b, base - margin)))
                pairs[j] = b, a

            if step == 0:
                # Expire one steady grant and promote a waiting request.
                u = draw(steady)
                v = steady + draw(len(pool) - steady)
                pool[u], pool[v] = pool[v], pool[u]
                batch.extend(((pool[u], outside()), (pool[v], -outside())))
            elif step == 5:
                batch.append((pool[draw(steady)], outside()))
            elif draw(3) == 0:
                batch.append((pool[steady + draw(len(pool) - steady)], -outside()))
            requests.append(tuple(batch))
        requests.append(requests[-1][:2])  # unchanged renewal

    return {"resource-requests": ((tuple(scores), k), requests)}


class _Allocator:
    def __init__(self, spec):
        initial, self.k = spec
        self.scores = list(initial)
        self.first = (-_BAND, 0)
        self.last = (_BAND, len(initial) - 1)
        self.ahead = {}
        self.edge = {}
        for i, score in enumerate(initial):
            if score >= -_BAND:
                tier = self.ahead if score > _BAND else self.edge
                tier[i] = (-score, i)
        self._commit(True)

    def _recenter(self):
        # Bound the window by complete keys so even a tie of size N splits.
        order = sorted((-s, i) for i, s in enumerate(self.scores))
        start = max(0, self.k - _PAD)
        stop = min(len(order), self.k + _PAD)
        self.first, self.last = order[start], order[stop - 1]
        self.ahead = {key[1]: key for key in order[:start]}
        self.edge = {key[1]: key for key in order[start:stop]}

    def _commit(self, prefix_changed):
        p, f = len(self.ahead), len(self.edge)
        if not p <= self.k <= p + f or f > 4 * _PAD:
            self._recenter()
            prefix_changed = True
        if prefix_changed:
            self.prefix = tuple(sorted(self.ahead, key=self.ahead.__getitem__))
        needed = self.k - len(self.prefix)
        boundary = sorted(self.edge, key=self.edge.__getitem__)
        self.answer = self.prefix + tuple(boundary[:needed])

    def apply(self, request):
        ahead, edge = self.ahead, self.edge
        scores = self.scores
        prefix_changed = edge_changed = False
        for i, score in request:
            if score == scores[i]:
                continue
            scores[i] = score
            key = (-score, i)
            if key < self.first:
                ahead[i] = key
                edge.pop(i, None)
                prefix_changed = True
            else:
                if ahead.pop(i, None) is not None:
                    prefix_changed = True
                if key <= self.last:
                    edge[i] = key
                    edge_changed = True
                elif edge.pop(i, None) is not None:
                    edge_changed = True
        if prefix_changed or edge_changed:
            self._commit(prefix_changed)
        return self.answer


def special(spec):
    return _Allocator(spec)
