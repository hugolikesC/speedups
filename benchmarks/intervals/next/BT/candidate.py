"""Online interval folds with lazy directional products at binary dividers."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.mutable = False
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.single = states == 1
        self.stride = max(1, width // 4)
        blocks = (len(items) + width - 1) // width
        self.base = 1 << max(0, blocks - 1).bit_length()
        self.limit = max(16384, 4 * blocks, 63 * states)
        self.side_limit = max(4096, 8 * (len(items) // self.stride + 1))
        self.clear()

    def clear(self):
        self.recent = {}
        self.layers = {}
        self.leaves = {}
        self.sides = 0
        self.tree = {}
        self.tree_size = 0
        self.powers = {}
        self.power_size = 0
        self.started = False
        self.anchor = None
        self.after_edit = 0

    def _raw(self, lo, hi, state):
        piece = self.data[lo:hi]
        return self.scan(tuple(piece) if self.mutable else piece, lo, state)

    def _arm(self, row, edge, pivot, left):
        # Keys are included endpoint positions. At this level a position
        # belongs to exactly one divider and only one side of that divider.
        w = self.stride
        if left:
            aligned = edge + (-edge) % w
            stop, step = pivot, w
        else:
            aligned = edge - (edge + 1) % w
            stop, step = pivot - 1, -w

        # Find the closest already built endpoint towards the divider.
        pos = aligned
        while pos != stop and pos not in row:
            pos += step
        answer = None if pos == stop else row[pos]
        join, leaves = self.join, self.leaves
        while pos != aligned:
            pos -= step
            start = pos if left else pos + 1 - w
            block = leaves.get(start)
            if block is None:
                block = leaves[start] = self._raw(start, start + w, 0)
            if answer is None:
                answer = block
            elif left:
                answer = 0, join(block[1], answer[1])
            else:
                answer = 0, join(answer[1], block[1])
            row[pos] = answer

        if edge != aligned:
            if left:
                fragment = self._raw(edge, aligned, 0)
                answer = fragment if answer is None else (0, join(fragment[1], answer[1]))
            else:
                fragment = self._raw(aligned + 1, edge + 1, 0)
                answer = fragment if answer is None else (0, join(answer[1], fragment[1]))
            row[edge] = answer
        return answer

    def _across(self, lo, hi):
        w = self.stride
        right = hi - 1
        a, b = lo // w, right // w
        shift = (a ^ b).bit_length() - 1
        row = self.layers.get(shift)
        if row is None:
            row = self.layers[shift] = {}
        x, y = row.get(lo), row.get(right)
        if x is None or y is None:
            pivot = ((b >> shift) << shift) * w
            size = len(row)
            if x is None:
                x = self._arm(row, lo, pivot, True)
            if y is None:
                y = self._arm(row, right, pivot, False)
            self.sides += len(row) - size
            if self.sides > self.side_limit:
                self.layers.clear()
                self.sides = 0
        return 0, self.join(x[1], y[1])

    def _node(self, i, state):
        # Heap-indexed binary tree. The rightmost subtree may be clipped.
        cached = self.tree.get(i)
        if cached is not None:
            if self.single:
                return cached
            hit = cached.get(state)
            if hit is not None:
                return hit
        if i >= self.base:
            lo = (i - self.base) * self.width
            pair = self._raw(lo, lo + self.width, state)
        else:
            pair = self._node(i * 2, state)
            span = self.base >> (i.bit_length() - 1)
            mid = (i * span - self.base + span // 2) * self.width
            if mid < self.n:
                end, val = self._node(i * 2 + 1, pair[0])
                pair = end, self.join(pair[1], val)
        if self.single:
            self.tree[i] = pair
        elif cached is None:
            self.tree[i] = {state: pair}
        else:
            cached[state] = pair
        self.tree_size += 1
        return pair

    def _range(self, lo, hi, state):
        if lo == 0 and hi == self.n:
            return self._node(1, state)
        w = self.width
        if hi - lo < 2 * w:
            return self._raw(lo, hi, state)
        first, last = (lo + w - 1) // w, hi // w
        total = self.identity
        if lo < first * w:
            state, total = self._raw(lo, first * w, state)
        i = self.base + first
        stop = self.base + last
        while i < stop:
            power = min((i & -i).bit_length(), (stop - i).bit_length()) - 1
            state, part = self._node(i >> power, state)
            total = self.join(total, part)
            i += 1 << power
        if last * w != hi:
            state, part = self._raw(last * w, hi, state)
            total = self.join(total, part)
        return state, total

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.identity
        key = lo, hi, state
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        if hi - lo <= 2 * self.stride:
            pair = self._raw(lo, hi, state)
        elif not self.started:
            self.started = True
            self.anchor = lo, hi
            pair = self._raw(lo, hi, state)
        elif not self.single or self.after_edit or (lo == 0 and hi == self.n):
            if self.after_edit:
                self.after_edit -= 1
            pair = self._range(lo, hi, state)
            if self.tree_size > self.limit:
                self.tree.clear()
                self.tree_size = 0
        elif not self.layers and (self.anchor is None or
                                  hi < self.anchor[0] + self.stride or
                                  lo > self.anchor[1] - self.stride):
            # No nearby demand yet. Avoid constructing a row for a walk
            # through disjoint data.
            self.anchor = lo, hi
            pair = self._raw(lo, hi, state)
        else:
            pair = self._across(lo, hi)
        if len(self.recent) >= 512:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def _power(self, levels, level, index, state):
        if not level:
            answer = self.scan((self.data[index],), index, state)
        else:
            lower = levels[level - 1]
            x = lower.get(state)
            if x is None:
                x = self._power(levels, level - 1, index, state)
            y = lower.get(x[0])
            if y is None:
                y = self._power(levels, level - 1, index, x[0])
            answer = y[0], self.join(x[1], y[1])
        levels[level][state] = answer
        self.power_size += 1
        return answer

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        levels = self.powers.get(index)
        if levels is None:
            levels = self.powers[index] = []
        k = count.bit_length() - 1
        while len(levels) <= k:
            levels.append({})
        pair = levels[k].get(state)
        if pair is None:
            pair = self._power(levels, k, index, state)
        count -= 1 << k
        if count:
            state, total = pair
            join = self.join
            while count:
                k = count.bit_length() - 1
                nxt = levels[k].get(state)
                if nxt is None:
                    nxt = self._power(levels, k, index, state)
                state, total = nxt[0], join(total, nxt[1])
                count -= 1 << k
            pair = state, total
        if self.power_size > self.limit:
            self.powers.clear()
            self.power_size = 0
        return pair

    def replace(self, edits):
        if not edits:
            return
        if not self.mutable:
            self.data = list(self.data)
            self.mutable = True
        dirty = set()
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            self.data[pos] = value
            dirty.add(pos // self.width)
            if self.leaves:
                self.leaves.pop(pos - pos % self.stride, None)
            if self.powers:
                removed = self.powers.pop(pos, None)
                if removed:
                    self.power_size -= sum(map(len, removed))
        if not dirty:
            return
        self.recent.clear()
        self.layers.clear()
        self.sides = 0
        self.anchor = None
        self.after_edit = 2
        if 2 * len(dirty) * self.width >= self.n:
            self.tree.clear()
            self.tree_size = 0
            self.started = False
        elif self.tree:
            for block in dirty:
                i = self.base + block
                while i:
                    dropped = self.tree.pop(i, None)
                    if dropped is None:
                        break
                    self.tree_size -= 1 if self.single else len(dropped)
                    i //= 2
