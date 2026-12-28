"""Exact dispatch lists for a fixed pool of reusable task slots."""

from random import Random


_VACANT = -(10**12)
_LEVELS = 32
_HIGH = _LEVELS + 1


def _take(pool, count, draw):
    """Sample a prefix without replacement in a disposable, ordered list."""
    for i in range(count):
        j = i + int(draw() * (len(pool) - i))
        pool[i], pool[j] = pool[j], pool[i]
    return pool[:count]


def cases(seed):
    """Generate polls, completions, cancellations, promotions and new work."""
    draw = Random(seed).random
    rounds = 80 + int(draw() * 13)
    capacity, target, k = 8192, 6144, 1024
    scores = [_VACANT] * capacity
    live = target
    for slot in _take(list(range(capacity)), live, draw):
        scores[slot] = 1 + int(draw() * _LEVELS)

    initial = tuple(scores)
    requests = []
    for tick in range(rounds):
        if tick % 17 == 0:
            requests.append(())
            continue

        # Choose from disjoint regions of the queue before the batch.
        ranked = sorted(range(capacity), key=scores.__getitem__, reverse=True)
        if tick % 11 == 0:
            done = 512 + int(draw() * 128)
        else:
            done = 128 + int(draw() * 192)
        cancelled = int(draw() * 48)
        promoted = 48 + int(draw() * 144)
        next_live = target + int(draw() * 97) - 48
        arrivals = done + cancelled + next_live - live
        finished = _take(ranked[:k], done, draw)
        waiting = _take(ranked[k:live], cancelled + promoted, draw)
        incoming = _take(ranked[live:], arrivals, draw)

        batch = [(slot, _VACANT) for slot in finished + waiting[:cancelled]]
        for slot in waiting[cancelled:]:
            bump = 1 + int(draw() * 6)
            batch.append((slot, min(_LEVELS, scores[slot] + bump)))
        for slot in incoming:
            batch.append((slot, 1 + int(draw() * _LEVELS)))
        for slot, value in batch:
            scores[slot] = value
        live = next_live
        requests.append(tuple(batch))

    return {"dispatch-queue": ((initial, k), requests)}


def _band(score):
    if score < 1:
        return 0
    if score > _LEVELS:
        return _HIGH
    return score


class _Queue:
    def __init__(self, spec):
        initial, self._k = spec
        self._scores = list(initial)
        self._members = [set() for _ in range(_HIGH + 1)]
        self._ordered = [None] * (_HIGH + 1)
        self._answer = None
        for slot, score in enumerate(initial):
            self._members[_band(score)].add(slot)

    def apply(self, request):
        scores, members, ordered = self._scores, self._members, self._ordered
        for slot, score in request:
            old = scores[slot]
            if score == old:
                continue
            src, dst = _band(old), _band(score)
            if src != dst:
                members[src].remove(slot)
                members[dst].add(slot)
                ordered[src] = None
            # Two different scores can share an outer band.
            ordered[dst] = None
            scores[slot] = score
            self._answer = None

        if self._answer is not None:
            return self._answer

        result = []
        for band in range(_HIGH, -1, -1):
            if not members[band]:
                continue
            ids = ordered[band]
            if ids is None:
                if 1 <= band <= _LEVELS:
                    ids = sorted(members[band])
                else:
                    ids = sorted(members[band], key=lambda i: (-scores[i], i))
                ordered[band] = ids
            need = self._k - len(result)
            if len(ids) >= need:
                result.extend(ids[:need])
                break
            result.extend(ids)

        self._answer = tuple(result)
        return self._answer


def special(spec):
    """Build an independent dispatch index with lazy per-band sorting."""
    return _Queue(spec)
