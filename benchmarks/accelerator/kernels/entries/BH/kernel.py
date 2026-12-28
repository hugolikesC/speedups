"""Exact repeated-block and contiguous-slice reuse for integer streams."""

from collections import OrderedDict
from heapq import nlargest
from itertools import chain, islice
from operator import itemgetter


def _unit(items, hint):
    """Return a prefix whose repetitions, truncated to length, equal items."""
    n = len(items)
    if n < 8:
        return items
    half = n // 2
    if 0 < hint <= half and items[0] == items[hint] and items[-1] == items[-1 - hint]:
        if items[hint:] == items[:-hint]:
            return items[:hint]
    # A period must bring the initial key back. Limit unsuccessful trials
    # even for many repeated starting keys followed by a late mismatch.
    pos = 0
    for _ in range(3):
        try:
            pos = items.index(items[0], pos + 1, half + 1)
        except ValueError:
            return items
        if pos != hint and items[-1] == items[-1 - pos] and items[pos:] == items[:-pos]:
            return items[:pos]
    # A common first key can obscure the cycle. Try one independent anchor.
    centre = (n - 1) // 2
    try:
        pos = items.index(items[centre], centre + 1, centre + 1 + half) - centre
    except ValueError:
        return items
    if items[0] == items[pos] and items[pos:] == items[:-pos]:
        return items[:pos]
    return items


def _locate(block, saved):
    """Try both edges, then one interior occurrence of the first key."""
    width = len(saved)
    last = len(block) - width
    if block[0] == saved[0] and block[:width] == saved:
        return 0, False
    if last and block[last] == saved[0] and block[last:] == saved:
        return last, False
    if block[-1] == saved[0] and block[last:][::-1] == saved:
        return last, True
    if last and block[0] == saved[-1] and block[:width][::-1] == saved:
        return 0, True
    if last > 1 and width >= 4:
        try:
            start = block.index(saved[0], 1, last)
        except ValueError:
            return -1, False
        if block[start:start + width] == saved:
            return start, False
    return -1, False


def _leaders(values, k):
    # nlargest is stable for equal keys. Each pair carries a local position.
    order = nlargest(k, range(len(values)), key=values.__getitem__)
    return tuple((i, values[i]) for i in order)


def _join(left, middle, right, width, k):
    if not left and not right:
        return middle
    offset = len(left)
    entries = chain(enumerate(left), ((offset + i, v) for i, v in middle),
                    enumerate(right, offset + width))
    return nlargest(k, entries, key=itemgetter(1))


def _rank(leaders, period, length, k):
    if period == length or k == 1:
        return tuple(i for i, _ in leaders)
    # Iterate copies inside each equal-score group. Iterating groups inside
    # copies would rank a low first-copy score above a high second-copy one.
    answer = []
    start = 0
    while start < len(leaders):
        stop = start + 1
        while stop < len(leaders) and leaders[stop][1] == leaders[start][1]:
            stop += 1
        group = leaders[start:stop]
        for offset in range(0, length, period):
            for index, _ in group:
                pos = offset + index
                if pos >= length:
                    break
                answer.append(pos)
                if len(answer) == k:
                    return tuple(answer)
        start = stop
    return tuple(answer)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.values = {}
        self.reads = {}
        self.posts = OrderedDict() if capacity else {}
        self._forget_slice()

    def _forget_slice(self):
        self.keys = self.page = ()
        self.forward = self.backward = None
        self.pinned = False

    def _change(self, changes):
        fields = self.fields
        dirty = {f for f, v in changes.items() if fields[f] != v}
        fields.update(changes)
        if dirty and self.reads:
            stale = [x for x, used in self.reads.items() if not dirty.isdisjoint(used)]
            if stale:
                self._forget_slice()
                for x in stale:
                    del self.values[x]
                    del self.reads[x]

    def _resolve(self, keys):
        if not keys:
            return ()
        values = self.values
        if values:
            try:
                return tuple(map(values.__getitem__, keys))
            except KeyError:
                pass
        score, post, posts = self.score, self.post, self.posts
        fields = self.fields
        track = fields is not None and self.capacity != 0
        if track:
            def read(name):
                used.add(name)
                return fields[name]
        elif fields is not None:
            read = fields.__getitem__
        reply = []
        for x in keys:
            value = values.get(x)
            if value is None:
                if fields is None:
                    raw = score(x)
                elif track:
                    used = set()
                    raw = score(x, read)
                    if used:
                        self.reads[x] = used
                else:
                    raw = score(x, read)
                value = posts.get(raw)
                if value is None:
                    posts[raw] = value = post(raw)
                values[x] = value
            reply.append(value)
        return tuple(reply)

    def _trim(self, block, protected):
        # Evict only after every current key has had the chance to hit.
        c = self.capacity
        values, posts = self.values, self.posts
        if not c:
            values.clear()
            posts.clear()
            return
        if len(values) > c:
            if protected and len(values) <= 2 * c:
                # All c previous keys were matched in the saved slice.
                # Only this frame's extra keys can be at the insertion tail.
                while len(values) > c:
                    x, _ = values.popitem()
                    self.reads.pop(x, None)
            else:
                # Preserve the slice, then other current keys and finally
                # spare old entries. Rebuild after large temporary growth.
                keep = dict.fromkeys(self.keys)
                if len(keep) < c:
                    keep.update(dict.fromkeys(block))
                if len(keep) < c:
                    for x in reversed(values):
                        keep[x] = None
                        if len(keep) == c:
                            break
                self.values = {x: values[x] for x in islice(keep, c)}
                if self.reads:
                    self.reads = {x: self.reads[x] for x in self.values if x in self.reads}
        if len(posts) > 2 * c:
            recent = list(islice(reversed(posts), c))
            self.posts = OrderedDict((v, posts[v]) for v in reversed(recent))
        else:
            while len(posts) > c:
                posts.popitem(last=False)

    def apply(self, items, changes):
        if changes:
            self._change(changes)
        if not items:
            return ()
        if items == self.keys:
            if self.k is None:
                return self.page
            return tuple(i for i, _ in self.forward)
        block = _unit(items, len(self.keys))
        p, n, c, k = len(block), len(items), self.capacity, self.k
        width = min(c, p) if c else p
        offset, backwards = (-1, False)
        if width == len(self.keys):
            offset, backwards = _locate(block, self.keys)
        protected = offset >= 0 and self.pinned
        if offset < 0:
            offset = 0
            keys = block[:width]
            page = self._resolve(keys)
            middle = _leaders(page, k) if k is not None else None
            if c:
                self.keys, self.page = keys, page
                self.forward, self.backward = middle, None
                self.pinned = width == c and len(set(keys)) == c
        elif backwards:
            if k is None:
                page = self.page[::-1]
            else:
                if self.backward is None:
                    self.backward = _leaders(self.page[::-1], k)
                middle = self.backward
        else:
            page, middle = self.page, self.forward

        left = self._resolve(block[:offset])
        right = self._resolve(block[offset + width:])
        self._trim(block, protected)
        if k is not None:
            leaders = _join(left, middle, right, width, k)
            return _rank(leaders, p, n, k)
        full = left + page + right
        if p == n:
            return full
        copies, rest = divmod(n, p)
        return full * copies + full[:rest]


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
