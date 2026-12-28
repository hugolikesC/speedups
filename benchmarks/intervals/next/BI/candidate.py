"""Ordered range products with lazily reached states on each side of a split."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Intervals(items, scan, join, identity, width, states)


class _Intervals:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.empty = scan, join, identity
        self.states = states
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.capacity = 1 << max(0, self.blocks - 1).bit_length()
        # Any interval longer than width crosses a binary split at least
        # this coarse. Collapse short low-order jumps into one raw scan.
        self.grain = 1 << (width.bit_length() - 1)
        self.mask = -max(1, self.grain // 8)
        self.budget = max(8192, 8 * (1 + self.n // self.grain) * states)
        self.clear()

    def clear(self):
        self.recent = {}
        self.tree = None
        self.rows = {}
        self.slots = 0
        self.powers = {}
        self.power_count = 0

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _root(self, node, first, size):
        """Stateless whole-array tournament, with a clipped right edge."""
        result = self.tree[node]
        if result is None:
            if size == 1:
                start = first * self.width
                result = self._raw(start, start + self.width, 0)
            else:
                half = size >> 1
                result = self._root(2 * node, first, half)
                if first + half < self.blocks:
                    other = self._root(2 * node + 1, first + half, half)
                    result = (0, self.join(result[1], other[1]))
            self.tree[node] = result
        return result

    def _left(self, rows, pivot, d, state):
        # Follow the chronological path inward. An earlier prefix changes
        # the state needed at the next suffix. Fill the reached cells back.
        pending = []
        while True:
            row = rows[state]
            result = row.get(d)
            if result is not None:
                if not pending:
                    return result
                break
            self.slots += 1
            if self.states == 1 and d - 1 in row:
                parent = d - 1
            else:
                parent = d & (d - 1) & self.mask
            result = self._raw(pivot - d, pivot - parent, state)
            if not parent:
                row[d] = result
                break
            state, value = result
            pending.append((row, d, value))
            d = parent
        for row, length, value in reversed(pending):
            result = row[length] = (result[0], self.join(value, result[1]))
        return result

    def _right(self, row, pivot, d, state):
        # Every prefix here starts at the split in the same state.
        pending = []
        while True:
            result = row.get(d)
            if result is not None:
                if not pending:
                    return result
                break
            self.slots += 1
            if d - 1 in row:
                parent = d - 1
            else:
                parent = d & (d - 1) & self.mask
            if not parent:
                result = row[d] = self._raw(pivot, pivot + d, state)
                break
            pending.append(d)
            d = parent
        for length in reversed(pending):
            end, value = self._raw(pivot + d, pivot + length, result[0])
            result = row[length] = (end, self.join(result[1], value))
            d = length
        return result

    def _range(self, lo, hi, state):
        half = 1 << ((lo ^ (hi - 1)).bit_length() - 1)
        pivot = (hi - 1) & -half
        sides = self.rows.get(pivot)
        if sides is None:
            sides = self.rows[pivot] = ([{} for _ in range(self.states)],
                                        [{} for _ in range(self.states)])
        left, right = sides
        state, a = self._left(left, pivot, pivot - lo, state)
        end, b = self._right(right[state], pivot, hi - pivot, state)
        if self.slots > self.budget:
            self.rows.clear()
            self.slots = 0
        return end, self.join(a, b)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.empty
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        if lo == 0 and hi == self.n and self.states == 1 and self.blocks > 1:
            if self.tree is None:
                self.tree = [None] * (2 * self.capacity)
            pair = self._root(1, 0, self.capacity)
        elif self.states <= 8 and hi - lo > self.width:
            pair = self._range(lo, hi, state)
        else:
            pair = self._raw(lo, hi, state)
        if len(self.recent) >= 256:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def _power(self, index, rows, state, level):
        """Each list holds powers of one item from one entering state."""
        powers = rows.get(state)
        if powers is None:
            powers = rows[state] = [self.scan((self.data[index],), index, state)]
            self.power_count += 1
        while len(powers) <= level:
            mid, value = powers[-1]
            lower = len(powers) - 1
            other = rows.get(mid)
            if other is None or len(other) <= lower:
                end, part = self._power(index, rows, mid, lower)
            else:
                end, part = other[lower]
            powers.append((end, self.join(value, part)))
            self.power_count += 1
        return powers[level]

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.empty
        key = ~index, count, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        rows = self.powers.get(index)
        if rows is None:
            rows = self.powers[index] = {}
        level = count.bit_length() - 1
        powers = rows.get(state)
        if powers is None or len(powers) <= level:
            state, value = self._power(index, rows, state, level)
        else:
            state, value = powers[level]
        remaining = count - (1 << level)
        while remaining:
            level = remaining.bit_length() - 1
            powers = rows.get(state)
            if powers is None or len(powers) <= level:
                state, part = self._power(index, rows, state, level)
            else:
                state, part = powers[level]
            value = self.join(value, part)
            remaining -= 1 << level
        if self.power_count > max(16384, 63 * self.states):
            self.powers.clear()
            self.power_count = 0
        if len(self.recent) >= 256:
            self.recent.clear()
        pair = self.recent[key] = (state, value)
        return pair

    def _trim(self, block):
        # Each indexed split is aligned to a multiple of grain. Keep the
        # opposite side because it is indexed by its own entering state.
        pos = block * self.grain
        half = self.grain
        while half < self.n:
            pivot = (pos & -(2 * half)) + half
            sides = self.rows.get(pivot)
            if sides is not None:
                for row in sides[0 if pos < pivot else 1]:
                    row.clear()
            half <<= 1

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        changed = set()
        for index, value in edits:
            if self.data[index] is value:
                continue
            self.data[index] = value
            changed.add(index // self.grain)
            if self.powers:
                self.powers.pop(index, None)
            if self.tree is not None:
                node = self.capacity + index // self.width
                while node and self.tree[node] is not None:
                    self.tree[node] = None
                    node >>= 1
        if changed:
            self.recent.clear()
            if self.rows:
                if len(changed) * 2 * self.grain >= self.n:
                    self.rows.clear()
                    self.slots = 0
                else:
                    for block in changed:
                        self._trim(block)
