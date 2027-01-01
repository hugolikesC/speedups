"""Ordered interval reduction with a sparse repair queue and per-item powers."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.pages = {}
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width = width
        self.single = states == 1
        blocks = (self.n + width - 1) // width
        self.height = max(0, blocks - 1).bit_length()
        self.base = 1 << self.height
        self.stop = self.base + blocks
        self.limit = max(8192, 63 * states)
        self.clear()

    def clear(self):
        self.tree = self.flags = None
        self.pending = []
        self.recent = {}
        self.runs = {}
        self.powers = 0

    def replace(self, edits):
        if not edits:
            return
        pages, marks, w = self.pages, self.flags, self.width
        positions = [] if self.recent else None
        for i, value in edits:
            block, off = divmod(i, w)
            page = pages.get(block)
            if page is None:
                if self.items[i] is value:
                    continue
                start = i - off
                pages[block] = page = list(self.items[start:start + w])
            elif page[off] is value:
                continue
            page[off] = value
            if positions is not None:
                positions.append(i)
            if self.runs:
                old = self.runs.pop(i, None)
                if old is not None:
                    self.powers -= sum(map(len, old[0].values()))
            if marks is not None:
                leaf = self.base + block
                if marks[leaf] == 1:
                    marks[leaf] = 2
                    self.pending.append(leaf)
        if positions:
            positions.sort()
            self.recent = {
                key: answer for key, answer in self.recent.items()
                if bisect_left(positions, key[0]) == bisect_left(positions, key[1])
            }

    def _piece(self, lo, hi):
        # Only a short unaligned scan can cross pages, at most three of them.
        if not self.pages:
            return self.items[lo:hi]
        w = self.width
        block, off = divmod(lo, w)
        stop = lo - off + w
        if hi > stop:
            return self._piece(lo, stop) + self._piece(stop, hi)
        page = self.pages.get(block)
        if page is None:
            return self.items[lo:hi]
        if not off and hi == stop:
            return tuple(page)
        return tuple(page[off:off + hi - lo])

    def _allocate(self):
        self.tree = [None] * (2 * self.base)
        # 0 absent, 1 present, 2 queued. None is a legal contribution.
        self.flags = bytearray(len(self.tree))

    def _build(self):
        """First complete reduction with one possible incoming state."""
        self._allocate()
        tree, flags, w = self.tree, self.flags, self.width
        scan, join = self.scan, self.join
        for leaf, pos in enumerate(range(0, self.n, w), self.base):
            tree[leaf] = scan(self._piece(pos, pos + w), pos, 0)[1]
            flags[leaf] = 1
        for i in range(self.base - 1, 0, -1):
            left = i + i
            if flags[left]:
                a = tree[left]
                tree[i] = join(a, tree[left + 1]) if flags[left + 1] else a
                flags[i] = 1
        return 0, tree[1]

    def _repair(self):
        """All leaves enter first. Shared parents enter once, behind both children."""
        tree, marks, todo = self.tree, self.flags, self.pending
        base, w, pages = self.base, self.width, self.pages
        join, scan = self.join, self.scan
        for i in todo:
            marks[i] = 1
            if i >= base:
                pos = (i - base) * w
                value = scan(tuple(pages[i - base]), pos, 0)[1]
            else:
                left = i + i
                value = join(tree[left], tree[left + 1]) if marks[left + 1] else tree[left]
            if value is tree[i]:
                continue
            tree[i] = value
            parent = i >> 1
            if marks[parent] == 1:
                marks[parent] = 2
                todo.append(parent)
        todo.clear()

    def _retire(self):
        # A cached parent implies present children. Stop at the first gap.
        tree, flags = self.tree, self.flags
        for i in self.pending:
            while flags[i]:
                tree[i] = None
                flags[i] = 0
                i >>= 1
        self.pending.clear()

    def _node(self, i, state):
        """Read a complete aligned span, keeping one incoming state per node."""
        if self.flags[i]:
            entry = self.tree[i]
            if self.single:
                return 0, entry
            if entry[0] == state:
                return entry[1]
        if i >= self.base:
            lo = (i - self.base) * self.width
            pair = self.scan(self._piece(lo, lo + self.width), lo, state)
        else:
            mid, left = self._node(i + i, state)
            right = i + i + 1
            # The first leaf under the right child may be past the clipped end.
            if right << (self.height - i.bit_length()) >= self.stop:
                pair = mid, left
            else:
                end, value = self._node(right, mid)
                pair = end, self.join(left, value)
        self.tree[i] = pair[1] if self.single else (state, pair)
        self.flags[i] = 1
        return pair

    def _range(self, lo, hi, state):
        if self.tree is None:
            self._allocate()
        elif self.pending:
            self._retire()
        if lo == 0 and hi == self.n:
            return self._node(1, state)
        w = self.width
        first = (lo + w - 1) // w
        stop = self.stop - self.base if hi == self.n else hi // w
        a, b = self.base + first, self.base + stop
        front, back = [], []
        while a < b:
            if a & 1:
                front.append(a)
            if b & 1:
                back.append(b - 1)
            a, b = (a + 1) >> 1, b >> 1
        front.extend(reversed(back))
        if lo < first * w:
            state, value = self.scan(self._piece(lo, first * w), lo, state)
        else:
            state, value = self._node(front.pop(0), state)
        for node in front:
            state, extra = self._node(node, state)
            value = self.join(value, extra)
        if stop * w < hi:
            pos = stop * w
            state, extra = self.scan(self._piece(pos, hi), pos, state)
            value = self.join(value, extra)
        return state, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.single and lo == 0 and hi == self.n:
            if self.tree is None:
                return self._build()
            if not self.flags[1]:
                if self.pending:
                    self._retire()
                return self._node(1, 0)
            if self.pending:
                try:
                    self._repair()
                except BaseException:
                    self.clear()
                    raise
            return 0, self.tree[1]
        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is None:
            if hi - lo < 2 * self.width:
                answer = self.scan(self._piece(lo, hi), lo, state)
            else:
                answer = self._range(lo, hi, state)
            if len(self.recent) >= 256:
                self.recent.clear()
            self.recent[key] = answer
        return answer

    def _power(self, index, columns, state, depth):
        # Column q holds powers of two starting from q, with no missing levels.
        col = columns.get(state)
        if col is None:
            col = [self.scan(self._piece(index, index + 1), index, state)]
            columns[state] = col
            self.powers += 1
        while len(col) <= depth:
            mid, left = col[-1]
            if mid == state:
                end, right = mid, left
            else:
                end, right = self._power(index, columns, mid, len(col) - 1)
            col.append((end, self.join(left, right)))
            self.powers += 1
        return col[depth]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        profile = self.runs.get(index)
        if profile is None:
            self.runs[index] = profile = ({}, {})
        columns, exact = profile
        key = state, count
        hit = exact.get(key)
        if hit is not None:
            return hit
        depth = count.bit_length() - 1
        result = self._power(index, columns, state, depth)
        count ^= 1 << depth
        while count:
            depth = count.bit_length() - 1
            q, value = self._power(index, columns, result[0], depth)
            result = q, self.join(result[1], value)
            count ^= 1 << depth
        if len(exact) >= 32:
            exact.clear()
        exact[key] = result
        if self.powers > self.limit:
            self.runs.clear()
            self.powers = 0
        return result
