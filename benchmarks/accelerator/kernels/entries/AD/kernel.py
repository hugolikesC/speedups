"""Online mapping and position ranking with lazy per-key fan-out."""

from collections import defaultdict
from heapq import heapify, heappop, heappush
from itertools import islice


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)


class _Heads:
    """One live heap entry per key, plus a bounded number of obsolete entries."""

    def __init__(self, items, keys, values, k):
        slots = {x: [] for x in keys}
        for i, x in enumerate(items):
            group = slots[x]
            if len(group) < k:
                group.append(i)
        self.slots = slots
        self.live = {x: [-values[x], group[0], x] for x, group in slots.items()}
        self.heap = list(self.live.values())
        heapify(self.heap)

    def change(self, keys, values):
        live = self.live
        heap = self.heap
        rebuild = len(heap) + len(keys) > 2 * len(live)
        for x in keys:
            # A new record even for A -> B -> A distinguishes stale entries.
            head = [-values[x], self.slots[x][0], x]
            live[x] = head
            if not rebuild:
                heappush(heap, head)
        if rebuild:
            self.heap = list(live.values())
            heapify(self.heap)

    def top(self, k):
        heap, live, slots = self.heap, self.live, self.slots
        taken = []
        tails = []
        answer = []
        for _ in range(k):
            while heap and heap[0] is not live[heap[0][2]]:
                heappop(heap)
            if tails and (not heap or tails[0] < heap[0]):
                neg, pos, x, index = heappop(tails)
            else:
                head = heappop(heap)
                taken.append(head)
                neg, pos, x = head
                index = 0
            answer.append(pos)
            index += 1
            if len(answer) < k and index < len(slots[x]):
                heappush(tails, [neg, slots[x][index], x, index])
        for head in taken:
            heappush(heap, head)
        return tuple(answer), -neg


def _fresh(items, values, k):
    get = values.__getitem__
    if k is None:
        return tuple(map(get, items)), None
    points = list(map(get, items))
    indices = range(len(items))
    if k == 1:
        best = max(indices, key=points.__getitem__)
        return (best,), points[best]
    order = sorted(indices, key=points.__getitem__, reverse=True)
    return tuple(order[:k]), points[order[k - 1]]


class _Frame:
    """A snapshot whose position index is built only on a visible edit."""

    def __init__(self, items, keys, answer, cutoff):
        self.items = items
        self.keys = keys
        self.answer = answer
        self.cutoff = cutoff
        self.slots = None
        self.buffer = None
        self.heads = None

    def patch(self, edits, values, k):
        # Each edit maps a key to the final value it had before this frame.
        if len(self.keys) == 1:
            value = values[self.items[0]]
            if k is None:
                self.answer = (value,) * len(self.items)
            else:
                self.cutoff = value
            return
        if k is None:
            if len(edits) == len(self.keys):
                self.buffer = None
                self.answer = tuple(map(values.__getitem__, self.items))
                return
            if self.slots is None:
                slots = {x: [] for x in self.keys}
                for i, x in enumerate(self.items):
                    slots[x].append(i)
                self.slots = slots
            if self.buffer is None:
                self.buffer = list(self.answer)
            out = self.buffer
            for x in edits:
                value = values[x]
                for i in self.slots[x]:
                    out[i] = value
            self.answer = tuple(out)
            return

        if self.heads is not None:
            # Include edits below the cutoff in case it falls later.
            self.heads.change(edits, values)
        floor = self.cutoff
        boundary = self.answer[-1]
        for x, old in edits.items():
            new = values[x]
            if old > floor or new > floor:
                break
            if old == floor or new == floor:
                # A late tie cannot beat the previous last winning position.
                if self.heads is None or self.heads.slots[x][0] <= boundary:
                    break
        else:
            return
        if 3 * k >= len(self.items):
            # When output is dense, use a stable native sort.
            self.answer, self.cutoff = _fresh(self.items, values, k)
            return
        if self.heads is None:
            self.heads = _Heads(self.items, self.keys, values, k)
        self.answer, self.cutoff = self.heads.top(k)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.values = {}     # key -> final result, never a raw post input
        self.posts = {}      # raw post input -> final result
        self.deps = {}
        self.users = defaultdict(set)
        self.frame = None

    def _project(self, raw):
        value = self.posts.get(raw)
        if value is None:
            value = self.posts[raw] = self.post(raw)
        return value

    def _trim(self):
        count = len(self.posts)
        if count > self.capacity:
            # Leave space for the next batch and shed large temporary tables.
            keep = (self.capacity + 1) // 2
            self.posts = dict(islice(self.posts.items(), count - keep, None)) if keep else {}

    def _watched(self, x):
        fields = self.fields
        used = set()

        def read(field):
            used.add(field)
            return fields[field]

        raw = self.score(x, read)
        # A different read path can still produce exactly the old projection.
        old = self.deps.get(x)
        if old != used:
            if old:
                for field in old:
                    self.users[field].remove(x)
            for field in used:
                self.users[field].add(x)
            self.deps[x] = used
        return self._project(raw)

    def _forget(self, x):
        del self.values[x]
        if self.fields is not None:
            for field in self.deps.pop(x):
                self.users[field].remove(x)

    def _fill(self, keys):
        values = self.values
        missing = keys.difference(values)
        if not missing:
            return values
        if values and len(values) + len(missing) > self.capacity:
            for x in values.keys() - keys:
                self._forget(x)

        # Keep all current hits, then admit as many new keys as fit.
        pending = iter(missing)
        overflow = len(keys) > self.capacity
        admit = islice(pending, self.capacity - len(values)) if overflow else pending
        score, project = self.score, self._project
        if self.fields is None:
            for x in admit:
                values[x] = project(score(x))
        else:
            for x in admit:
                values[x] = self._watched(x)
        if overflow:
            # Temporary keys have no readers to register or unregister.
            values = values.copy()
            if self.fields is None:
                for x in pending:
                    values[x] = project(score(x))
            else:
                read = self.fields.__getitem__
                for x in pending:
                    values[x] = project(score(x, read))
        return values

    def apply(self, items, changes):
        frame = self.frame
        same = frame is not None and items == frame.items
        if same and not changes:
            return frame.answer
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users.get(name, ()))

        if same:
            if not dirty:
                return frame.answer
            edits = {}
            values = self.values
            for x in dirty:
                if x not in frame.keys:
                    self._forget(x)
                    continue
                old = values[x]
                new = self._watched(x)
                if old != new:
                    edits[x] = old
                    values[x] = new
            self._trim()
            if edits:
                frame.patch(edits, values, self.k)
            return frame.answer

        self.frame = None
        for x in dirty:
            self._forget(x)
        keys = set(items)
        values = self._fill(keys)
        self._trim()
        if len(keys) == 1:
            value = values[items[0]]
            if self.k is None:
                answer, cutoff = (value,) * len(items), None
            else:
                answer, cutoff = tuple(range(self.k)), value
        else:
            answer, cutoff = _fresh(items, values, self.k)
        if 0 < len(items) <= self.capacity:
            self.frame = _Frame(items, keys, answer, cutoff)
        return answer
