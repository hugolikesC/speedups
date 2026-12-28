"""Online ordered interval reductions with batched block repair."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    __slots__ = ("items", "scan", "join", "identity", "w", "n", "single",
                 "blocks", "bottom", "tree", "dirty", "previous", "answers",
                 "powers", "entries", "cutoff", "__weakref__")

    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.scan, self.join, self.identity = scan, join, identity
        self.w = width
        self.n = len(items)
        self.single = states == 1
        self.blocks = (self.n + width - 1) // width
        self.bottom = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def _retire(self):
        self.tree = None
        self.previous = None
        self.dirty = set()
        self.entries = 0
        self.cutoff = (self.blocks + 2) // 3

    def clear(self):
        self._retire()
        self.answers = {}
        self.powers = {}

    def _raw(self, lo, hi, state):
        piece = self.items if lo == 0 and hi == self.n else self.items[lo:hi]
        return self.scan(tuple(piece), lo, state)

    def _node(self, i, start, span, state):
        tree = self.tree
        bucket = tree[i]
        if bucket is not None:
            if self.single:
                return bucket
            if state in bucket:
                return bucket[state]
        if span == 1:
            pos = start * self.w
            pair = self._raw(pos, min(self.n, pos + self.w), state)
        else:
            half = span >> 1
            pair = self._node(i * 2, start, half, state)
            if start + half < self.blocks:
                end, right = self._node(i * 2 + 1, start + half, half, pair[0])
                pair = end, self.join(pair[1], right)
        if self.single:
            tree[i] = pair
        else:
            if bucket is None:
                tree[i] = {state: pair}
            else:
                bucket[state] = pair
            self.entries += 1
        return pair

    def _repair_root(self):
        # A complete one-state tree has every real child. Work upward one
        # level at a time, scheduling a parent only for a changed child.
        tree = self.tree
        frontier = set()
        for block in self.dirty:
            i = self.bottom + block
            pos = block * self.w
            pair = self._raw(pos, min(pos + self.w, self.n), 0)
            if pair[1] is not tree[i][1]:
                tree[i] = pair
                frontier.add(i >> 1)
        # A shallow repair makes it worth retaining more of the index
        # next time. The limit is a guess, never a validity test.
        if 2 * len(frontier) <= len(self.dirty):
            self.cutoff = (3 * self.blocks + 3) // 4
        else:
            self.cutoff = (self.blocks + 1) // 2
        if len(frontier) == 1:
            i = frontier.pop()
            while i:
                left, right = tree[i * 2], tree[i * 2 + 1]
                value = left[1] if right is None else self.join(left[1], right[1])
                if value is tree[i][1]:
                    return
                tree[i] = (0, value)
                i >>= 1
            return
        while frontier:
            parents = set()
            for i in frontier:
                left = tree[i * 2]
                right = tree[i * 2 + 1]
                value = left[1] if right is None else self.join(left[1], right[1])
                if value is not tree[i][1]:
                    tree[i] = (0, value)
                    if i > 1:
                        parents.add(i >> 1)
            frontier = parents

    def _sync(self, whole):
        tree = self.tree
        if self.single and whole and tree[1] is not None:
            self._repair_root()
        else:
            # An absent node cannot have a populated ancestor.
            for block in self.dirty:
                i = self.bottom + block
                while i and tree[i] is not None:
                    if not self.single:
                        self.entries -= len(tree[i])
                    tree[i] = None
                    i >>= 1
        self.dirty.clear()

    def _fold(self, lo, hi, state):
        whole = lo == 0 and hi == self.n
        if self.dirty:
            self._sync(whole)
        if whole:
            return self._node(1, 0, self.bottom, state)
        w = self.w
        first, end = (lo + w - 1) // w, hi // w
        pair = None
        if lo < first * w:
            pair = self._raw(lo, first * w, state)
            state = pair[0]
        while first < end:
            span = 1 << ((end - first).bit_length() - 1)
            if first:
                span = min(span, first & -first)
            i = (self.bottom + first) // span
            part = self._node(i, first, span, state)
            state = part[0]
            pair = part if pair is None else (state, self.join(pair[1], part[1]))
            first += span
        if end * w < hi:
            end_state, tail = self._raw(end * w, hi, state)
            pair = end_state, self.join(pair[1], tail)
        return pair

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        key = (lo, hi, state)
        cache = self.answers
        answer = cache.get(key)
        if answer is not None:
            return answer

        # Wait for two substantial overlapping misses from the same state.
        if self.tree is None and length >= 4 * self.w and 8 * length >= self.n:
            prior = self.previous
            self.previous = key
            if prior is not None and prior[2] == state:
                overlap = min(hi, prior[1]) - max(lo, prior[0])
                if (overlap * 2 >= min(length, prior[1] - prior[0])
                        and len(self.dirty) * self.w * 3 < overlap):
                    self.tree = [None] * (2 * self.bottom)
                    self.cutoff = (self.blocks + 1) // 2
                    self.previous = None
            self.dirty.clear()
        if self.tree is not None and length >= 2 * self.w:
            answer = self._fold(lo, hi, state)
            if self.entries > max(8192, 4 * self.blocks):
                self._retire()
        else:
            answer = self._raw(lo, hi, state)
        if len(cache) >= 64:
            cache.clear()
        cache[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        items, powers, cache = self.items, self.powers, self.answers
        track = self.tree is not None or self.previous is not None
        dirty, w = self.dirty, self.w
        changed = False
        for pos, value in edits:
            if items[pos] is value:
                continue
            changed = True
            items[pos] = value
            if powers:
                powers.pop(pos, None)
            if track:
                dirty.add(pos // w)

        # A broad write wave cancels the index and its admission history.
        if track and len(dirty) >= self.cutoff:
            self._retire()
        if not cache or not changed:
            return
        if len(edits) > 128:
            cache.clear()
            return
        if len(cache) == 1:
            lo, hi, _ = next(iter(cache))
            if (lo == 0 and hi == self.n) or any(lo <= i < hi for i, _ in edits):
                cache.clear()
            return
        positions = sorted(i for i, _ in edits)
        for key in tuple(cache):
            j = bisect_left(positions, key[0])
            if j < len(positions) and positions[j] < key[1]:
                del cache[key]

    def _grow(self, index, by_state, state, level):
        # Each list contains the powers of one item from one incoming state.
        row = by_state.get(state)
        if row is None:
            row = [self.scan((self.items[index],), index, state)]
            by_state[state] = row
        while len(row) <= level:
            mid, value = row[-1]
            half = len(row) - 1
            other = by_state.get(mid)
            if other is None or len(other) <= half:
                other = self._grow(index, by_state, mid, half)
            end, tail = other[half]
            row.append((end, self.join(value, tail)))
        return row

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        record = self.powers.get(index)
        if record is None:
            if len(self.powers) >= 64:
                self.powers.clear()
            record = self.powers[index] = ({}, {})
        rows, replies = record
        key = (state, count)
        answer = replies.get(key)
        if answer is not None:
            return answer
        level = count.bit_length() - 1
        row = rows.get(state)
        if row is None or len(row) <= level:
            row = self._grow(index, rows, state, level)
        answer = row[level]
        count -= 1 << level
        while count:
            state, value = answer
            level = count.bit_length() - 1
            row = rows.get(state)
            if row is None or len(row) <= level:
                row = self._grow(index, rows, state, level)
            end, tail = row[level]
            answer = end, self.join(value, tail)
            count -= 1 << level
        if len(replies) == 64:
            replies.clear()
        replies[key] = answer
        return answer
