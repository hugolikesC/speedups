"""Online interval composition with state-indexed gaps between edited spans."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)


class _View:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.mutable = False
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.n = len(items)
        blocks = (self.n + width - 1) // width
        self.leaves = 1 << (max(1, blocks) - 1).bit_length()
        self.edit_limit = min(8, self.n // 4)
        self.bulk_limit = (blocks + 1) // 2
        self.clear()

    def clear(self):
        self.tree = None
        self.recent = {}
        self.whole = False
        self.bulk = False
        self.previous = self.plan = self.cover = None
        self.powers = {}
        self.power_cost = 0

    def _raw(self, lo, hi, q):
        if hi == lo + 1:
            return self.scan((self.data[lo],), lo, q)
        return self.scan(tuple(self.data[lo:hi]), lo, q)

    def _node(self, node, lo, size, q):
        # Node numbers index a flat binary tree. A missing row means
        # every cached incoming state at this node has been retired.
        row = self.tree[node]
        if row is not None:
            if self.states == 1:
                return row
            hit = row[q] if self.states <= 16 else row.get(q)
            if hit is not None:
                return hit
        if size == 1:
            answer = self._raw(lo, lo + self.width, q)
        else:
            half = size >> 1
            mid = lo + half * self.width
            answer = self._node(node * 2, lo, half, q)
            if mid < self.n:
                end, right = self._node(node * 2 + 1, mid, half, answer[0])
                answer = end, self.join(answer[1], right)
        if self.states == 1:
            self.tree[node] = answer
        else:
            if row is None:
                row = [None] * self.states if self.states <= 16 else {}
                self.tree[node] = row
            elif self.states > 16 and len(row) == 16:
                row.clear()
            row[q] = answer
        return answer

    def _range(self, lo, hi, q):
        w = self.width
        if hi - lo <= 2 * w:
            return self._raw(lo, hi, q)
        if self.tree is None:
            self.tree = [None] * (2 * self.leaves)
        if lo == 0 and hi == self.n:
            return self._node(1, 0, self.leaves, q)
        first = (lo + w - 1) // w
        stop = hi // w
        have = lo < first * w
        if have:
            q, value = self._raw(lo, first * w, q)
        while first < stop:
            span = 1 << ((stop - first).bit_length() - 1)
            if first:
                span = min(span, first & -first)
            node = (self.leaves + first) // span
            q, part = self._node(node, first * w, span, q)
            value = self.join(value, part) if have else part
            have = True
            first += span
        if stop * w < hi:
            q, tail = self._raw(stop * w, hi, q)
            value = self.join(value, tail)
        return q, value

    def _prepare(self, positions):
        # Group adjacent edited indices. Each intervening gap has its own
        # lazily filled vector keyed by its actual incoming state.
        plan = []
        start = stop = 0
        for i in sorted(positions):
            if i > stop:
                if start < stop:
                    plan.append((start, stop, None))
                plan.append((stop, i, [None] * self.states))
                start = i
            stop = i + 1
        plan.append((start, stop, None))
        if stop < self.n:
            plan.append((stop, self.n, [None] * self.states))
        self.cover = positions
        self.plan = plan

    def _patched(self, q):
        for a, b, slots in self.plan:
            if slots is None:
                result = self._raw(a, b, q)
            else:
                result = slots[q]
                if result is None:
                    result = slots[q] = self._range(a, b, q)
            q, part = result
            value = self.join(value, part) if a else part
        return q, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        full = lo == 0 and hi == self.n
        if not full and hi - lo <= self.width:
            return self._raw(lo, hi, state)
        key = lo, hi, state
        reply = self.recent.get(key)
        if reply is not None:
            return reply
        if full:
            self.whole = True
        if full and self.plan is not None:
            reply = self._patched(state)
        elif full and self.bulk:
            self.bulk = False
            reply = self._raw(lo, hi, state)
        else:
            reply = self._range(lo, hi, state)
        if len(self.recent) >= 64:
            self.recent.clear()
        self.recent[key] = reply
        return reply

    def replace(self, edits):
        if not edits:
            return
        if not self.mutable:
            self.data = list(self.data)
            self.mutable = True
        changed = False
        track = self.whole and self.states <= 16 and self.edit_limit > 0
        positions = set() if track else None
        blocks = set() if 1 < self.bulk_limit <= len(edits) else None
        tree = self.tree
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            self.data[pos] = item
            changed = True
            if positions is not None:
                positions.add(pos)
                if len(positions) > self.edit_limit:
                    positions = None
            if self.powers:
                self.powers.pop(pos, None)
            if blocks is not None:
                blocks.add(pos // self.width)
            if tree is not None:
                node = self.leaves + pos // self.width
                while node and tree[node] is not None:
                    tree[node] = None
                    node >>= 1
        if not changed:
            return
        self.recent.clear()
        self.bulk = blocks is not None and len(blocks) >= self.bulk_limit
        if self.bulk:
            self.tree = None
        if not track:
            return
        prior, self.previous = self.previous, positions
        if self.plan is not None:
            if positions is not None and positions <= self.cover:
                return
            self.plan = self.cover = None
        if positions and prior:
            if positions <= prior:
                self._prepare(prior)
            else:
                union = positions | prior
                if len(union) <= self.edit_limit and max(union) - min(union) + 1 == len(union):
                    self._prepare(union)

    def _power(self, index, rows, level, q):
        row = rows[level]
        pair = row[q] if self.states <= 16 else row.get(q)
        if pair is not None:
            return pair
        if level:
            mid, first = self._power(index, rows, level - 1, q)
            end, second = self._power(index, rows, level - 1, mid)
            pair = end, self.join(first, second)
        else:
            pair = self.scan((self.data[index],), index, q)
        row[q] = pair
        if self.states > 16:
            self.power_cost += 1
        return pair

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        levels = self.powers.get(index)
        if levels is None:
            levels = self.powers[index] = []
        top = count.bit_length() - 1
        while len(levels) <= top:
            if self.states <= 16:
                levels.append([None] * self.states)
                self.power_cost += self.states
            else:
                levels.append({})
        q, value = self._power(index, levels, top, state)
        rest = count ^ (1 << top)
        while rest:
            level = rest.bit_length() - 1
            q, part = self._power(index, levels, level, q)
            value = self.join(value, part)
            rest ^= 1 << level
        if self.power_cost >= max(8192, 64 * self.states):
            self.powers.clear()
            self.power_cost = 0
        return q, value
