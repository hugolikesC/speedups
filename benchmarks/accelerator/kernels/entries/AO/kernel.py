"""Incremental map and position ranking for independent integer streams."""

from heapq import heapify, heappop, heappush, nlargest
from itertools import islice
from operator import itemgetter


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)


class _Gather:
    """Compile a repeated layout into a projection from dense source slots."""

    def __init__(self, items, values):
        self._slots = {key: i for i, key in enumerate(values)}
        self._cells = list(values.values())
        # Duplicates guarantee at least two indices, hence a tuple result.
        self._pick = itemgetter(*map(self._slots.__getitem__, items))

    def render(self, moved, values):
        for key in moved:
            self._cells[self._slots[key]] = values[key]
        return self._pick(self._cells)


class _Rank:
    """One indexed heap node per key, with an increasing chain of positions."""

    def __init__(self, items, values, k):
        self._k = k
        if len(values) == len(items):
            self._next = None
            self._heap = [(-v, p, x) for p, (x, v) in enumerate(values.items())]
        else:
            first = {}
            links = [-1] * len(items)
            for p in range(len(items) - 1, -1, -1):
                x = items[p]
                links[p] = first.get(x, -1)
                first[x] = p
            self._next = links
            self._heap = [(-v, first[x], x) for x, v in values.items()]
        self._rebuild()

    def _rebuild(self):
        heapify(self._heap)
        self._where = {node[2]: i for i, node in enumerate(self._heap)}

    def _repair(self, i, node):
        heap, where = self._heap, self._where
        if node < heap[i]:
            while i:
                parent = (i - 1) >> 1
                other = heap[parent]
                if other < node:
                    break
                heap[i] = other
                where[other[2]] = i
                i = parent
        else:
            size = len(heap)
            child = 2 * i + 1
            while child < size:
                if child + 1 < size and heap[child + 1] < heap[child]:
                    child += 1
                other = heap[child]
                if node < other:
                    break
                heap[i] = other
                where[other[2]] = i
                i = child
                child = 2 * i + 1
        heap[i] = node
        where[node[2]] = i

    def update(self, moved, values, previous):
        heap = self._heap
        bulk = len(moved) * len(heap).bit_length() >= len(heap)
        redraw = False
        for key in moved:
            i = self._where[key]
            old, p, _ = heap[i]
            new = -values[key]
            if not redraw and (min(old, new), p) <= self._cut:
                redraw = True
            node = (new, p, key)
            if bulk:
                heap[i] = node
            else:
                self._repair(i, node)
        if bulk:
            self._rebuild()
        return self.render() if redraw else previous

    def render(self):
        heap, links, k = self._heap, self._next, self._k
        if k == 1:
            self._cut = heap[0][:2]
            return (heap[0][1],)
        if links is None and k * 2 >= len(heap):
            prefix = sorted(heap)[:k]
            self._cut = prefix[-1][:2]
            return tuple(map(itemgetter(1), prefix))

        # The heap edges and equal-key chains form one heap-ordered tree.
        # A cursor of -1 denotes a chain node without heap children.
        pending = [(heap[0][0], heap[0][1], 0)]
        out = []
        while True:
            neg, p, i = heappop(pending)
            out.append(p)
            if len(out) == k:
                self._cut = (neg, p)
                return tuple(out)
            if i >= 0:
                child = 2 * i + 1
                if child < len(heap):
                    entry = heap[child]
                    heappush(pending, (entry[0], entry[1], child))
                    child += 1
                    if child < len(heap):
                        entry = heap[child]
                        heappush(pending, (entry[0], entry[1], child))
            if links is not None and links[p] >= 0:
                heappush(pending, (neg, links[p], -1))


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._state = None if initial is None else initial.copy()
        self._k = k
        self._cap = capacity
        self._values = {}
        self._posts = {}
        self._reads = {}
        self._users = {}
        self._items = self._reply = self._plan = None

    def _change(self, changes):
        state, users = self._state, self._users
        dirty = ()
        for name, value in changes.items():
            if state[name] != value:
                state[name] = value
                bucket = users.get(name)
                if bucket:
                    # No allocation for an irrelevant batch. A copy permits
                    # subscriptions to change during later evaluation.
                    if dirty:
                        dirty.update(bucket)
                    else:
                        dirty = bucket.copy()
        return dirty

    def _unlink(self, key, names):
        users = self._users
        for name in names:
            bucket = users[name]
            bucket.remove(key)
            if not bucket:
                del users[name]

    def _watched(self, key):
        seen = set()
        state = self._state

        def read(name):
            seen.add(name)
            return state[name]

        raw = self._score(key, read)
        old = self._reads.get(key)
        if old != seen:
            # A branch can change while raw or post(raw) stays equal.
            added = seen
            if old is not None:
                self._unlink(key, old - seen)
                added = seen - old
            for name in added:
                bucket = self._users.get(name)
                if bucket is None:
                    self._users[name] = {key}
                else:
                    bucket.add(key)
            self._reads[key] = seen
        return raw

    def _evaluate(self, key, keep):
        if self._state is None:
            raw = self._score(key)
        elif keep:
            raw = self._watched(key)
        else:
            raw = self._score(key, self._state.__getitem__)
        value = self._posts.get(raw)
        if value is None:
            self._posts[raw] = value = self._post(raw)
        return value

    def _trim(self):
        posts, cap = self._posts, self._cap
        if len(posts) > cap:
            if cap:
                recent = list(islice(reversed(posts), (cap + 1) // 2))
                self._posts = {x: posts[x] for x in reversed(recent)}
            else:
                self._posts = {}

    def _patch(self, dirty):
        values = self._values
        moved = []
        for key in dirty:
            value = self._evaluate(key, True)
            if value != values[key]:
                values[key] = value
                moved.append(key)
        self._trim()
        if moved:
            if self._k is not None:
                self._reply = self._plan.update(moved, values, self._reply)
            elif self._plan is None:
                self._reply = tuple(values.values())
            else:
                self._reply = self._plan.render(moved, values)
        return self._reply

    def _layout(self, items, dirty):
        # Insertion order is first occurrence order, also for unranked replies.
        current = dict.fromkeys(items)
        cap, old = self._cap, self._values
        keep = current if len(current) <= cap else dict.fromkeys(islice(current, cap))
        if self._reads:
            for key in self._reads.keys() - keep.keys():
                self._unlink(key, self._reads.pop(key))
        for key in current:
            value = old.get(key)
            if value is None or key in dirty:
                value = self._evaluate(key, keep is current or key in keep)
            current[key] = value
        if keep is not current:
            for key in keep:
                keep[key] = current[key]
        self._values = keep
        self._trim()
        self._items = self._reply = self._plan = None

        n, k = len(items), self._k
        unique = len(current) == n
        if not cap or n > cap:
            scores = (tuple(current.values()) if unique else
                      tuple(map(current.__getitem__, items)))
            if k is None:
                return scores
            if 8 * k < n:
                return tuple(nlargest(k, range(n), key=scores.__getitem__))
            return tuple(sorted(range(n), key=scores.__getitem__, reverse=True)[:k])

        self._items = items
        if k is not None:
            self._plan = _Rank(items, current, k)
            self._reply = self._plan.render()
        elif unique:
            self._reply = tuple(current.values())
        else:
            self._plan = _Gather(items, current)
            self._reply = self._plan.render((), current)
        return self._reply

    def apply(self, items, changes):
        dirty = self._change(changes) if changes else ()
        if items is self._items or items == self._items:
            return self._patch(dirty) if dirty else self._reply
        return self._layout(items, dirty)
