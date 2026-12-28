"""Online mapping and ranking with path-specific subscriptions."""

from collections import deque
from heapq import nlargest
from itertools import islice


def _order(scores, k):
    if k == 1:
        return (scores.index(max(scores)),)
    positions = range(len(scores))
    if k * 12 < len(scores):
        return tuple(nlargest(k, positions, key=scores.__getitem__))
    return tuple(sorted(positions, key=scores.__getitem__, reverse=True)[:k])


class _Ranking:
    """An optional sparse exception set around a large, tied middle band."""

    __slots__ = "limit", "base", "rare", "indices", "floor", "last"

    def __init__(self, n):
        self.limit = n // 32
        self.rare = self.indices = None

    def changed(self, positions, old, new):
        if self.rare is not None:
            if new == self.base:
                self.rare.difference_update(positions)
            else:
                self.rare.update(positions)
        # The first occurrence is the strongest tie-break for this key.
        best = max(old, new)
        return best > self.floor or (best == self.floor and positions[0] <= self.last)

    def select(self, scores, k):
        if self.rare is None or len(self.rare) > self.limit:
            n = len(scores)
            self.rare = None
            pivot = scores[n // 2]
            count = scores.count(pivot)
            if count <= self.limit:
                # If there are at most limit exceptions, any 2*limit+1
                # positions contain a strict majority of the common value.
                pivot = sorted(scores[:2 * self.limit + 1])[self.limit]
                count = scores.count(pivot)
            if n - count <= self.limit:
                self.base = pivot
                self.rare = ({i for i, v in enumerate(scores) if v != pivot}
                             if count < n else set())
                if self.indices is None:
                    self.indices = tuple(range(n))
        if self.rare is None:
            answer = _order(scores, k)
        elif not self.rare:
            answer = self.indices[:k]
        else:
            answer = self._sparse(scores, k)
        self.last = answer[-1]
        self.floor = scores[self.last]
        return answer

    def _sparse(self, scores, k):
        # Begin in position order, so stable sorts preserve ties on both sides.
        gaps = sorted(self.rare)
        out = [i for i in gaps if scores[i] > self.base]
        out.sort(key=scores.__getitem__, reverse=True)
        if len(out) >= k:
            return tuple(out[:k])
        start = 0
        for pos in gaps:
            if pos > start:
                out.extend(self.indices[start:min(pos, start + k - len(out))])
                if len(out) == k:
                    return tuple(out)
            start = pos + 1
        out.extend(self.indices[start:start + k - len(out)])
        if len(out) < k:
            lower = [i for i in gaps if scores[i] < self.base]
            lower.sort(key=scores.__getitem__, reverse=True)
            out.extend(lower[:k - len(out)])
        return tuple(out)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score, self._post = score, post
        self._k, self._cap = k, capacity
        self._fields = None if initial is None else initial.copy()
        self._users = {f: set() for f in initial} if capacity and initial else {}
        self._paths = {}
        self._values = {}
        self._posts = {}
        self._fifo = deque()
        self._frame = None

    def _invalidate(self, changes):
        fields, users = self._fields, self._users
        dirty = set()
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                dirty.update(users[name])
        for key in dirty:
            for group in self._paths.pop(key):
                group.remove(key)
            del self._values[key]
        return dirty

    def apply(self, items, changes):
        cap, fields, k = self._cap, self._fields, self._k
        dirty = ()
        if changes:
            if cap:
                dirty = self._invalidate(changes)
            else:
                fields.update(changes)

        previous = self._frame
        same = previous is not None and items == previous[0]
        retain = cap > 0 and len(items) <= cap
        slots = scores = ranking = None
        if same:
            _, slots, scores, ranking, reply = previous
            if not dirty:
                return reply
            work = dirty
        elif retain and fields is not None:
            slots = {}
            for pos, key in enumerate(items):
                slots.setdefault(key, []).append(pos)
            work = slots
        else:
            work = dict.fromkeys(items)

        score, post = self._score, self._post
        values, posts = self._values, self._posts
        users = self._users
        if fields is not None:
            untracked = fields.__getitem__

            # One recorder per frame. Each key starts with all old edges
            # removed, so membership also deduplicates repeated reads.
            def read(name):
                group = users[name]
                if key not in group:
                    group.add(key)
                    path.append(group)
                return fields[name]

        refresh = False
        for ordinal, key in enumerate(work):
            if same and key not in slots:
                continue
            if key in values:
                continue
            if fields is None:
                raw = score(key)
            elif ordinal < cap:
                path = self._paths[key] = []
                raw = score(key, read)
            else:
                raw = score(key, untracked)
            value = posts.get(raw)
            if value is None:
                value = posts[raw] = post(raw)
                if cap:
                    self._fifo.append(raw)
            values[key] = value
            if same:
                positions = slots[key]
                old = scores[positions[0]]
                if old != value:
                    for pos in positions:
                        scores[pos] = value
                    if ranking is None or ranking.changed(positions, old, value):
                        refresh = True

        if same:
            if refresh:
                reply = tuple(scores) if k is None else ranking.select(scores, k)
        else:
            mapped = map(values.__getitem__, items)
            if slots is None:
                if k is None:
                    reply = tuple(mapped)
                else:
                    ordered = list(mapped)
                    reply = (tuple(range(k)) if ordered.count(ordered[0]) == len(ordered)
                             else _order(ordered, k))
            else:
                scores = list(mapped)
                if k is None:
                    reply = tuple(scores)
                else:
                    ranking = _Ranking(len(items))
                    reply = ranking.select(scores, k)

        self._frame = (items, slots, scores, ranking, reply) if retain else None
        if not cap:
            self._values = {}
            self._posts = {}
        else:
            if len(values) > cap:
                # On an oversized layout only the first cap distinct keys
                # were eligible for new subscriptions. Keep that same set.
                keep = dict.fromkeys(islice(work, cap))
                for key in self._paths.keys() - keep.keys():
                    for group in self._paths.pop(key):
                        group.remove(key)
                self._values = {key: values[key] for key in keep}
            if len(posts) > 2 * cap:
                # Compact an oversized temporary table before retaining it.
                self._posts = dict(islice(posts.items(), len(posts) - cap, None))
                self._fifo = deque(self._posts)
            else:
                # One new raw score at capacity needs just one deletion.
                while len(posts) > cap:
                    del posts[self._fifo.popleft()]
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
