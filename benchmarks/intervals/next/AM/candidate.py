"""Lazy disjoint range folds with an editable hierarchy and repeated atoms."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)


class _View:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.single = states == 1
        self.width = width
        self.power_limit = max(16384, 63 * states)
        self.clear()

    def _layout(self, width):
        self.step = width
        self.blocks = (self.n + width - 1) // width
        self.capacity = 1 << max(0, self.blocks - 1).bit_length()

    def _forget_ranges(self):
        self.recent = {}
        self.arms = {}
        self.edges = {}
        self.low = self.n
        self.high = self.volume = 0

    def clear(self):
        self._layout(self.width)
        self._forget_ranges()
        self.tree = {}
        self.started = False
        self.runs = {}
        self.powers = {}
        self.created = 0

    def _read(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _part(self, start, size, state):
        """One aligned subtree. Every cached parent has all its live children."""
        key = (self.capacity + start) // size
        entry = self.tree.get(key)
        if entry is not None:
            if self.single:
                return entry
            hit = entry.get(state)
            if hit is not None:
                return hit

        if size == 1:
            pos = start * self.step
            result = self._read(pos, pos + self.step, state)
        else:
            half = size // 2
            result = self._part(start, half, state)
            if start + half < self.blocks:
                end, right = self._part(start + half, half, result[0])
                result = end, self.join(result[1], right)

        if self.single:
            self.tree[key] = result
        elif entry is None:
            self.tree[key] = {state: result}
        else:
            entry[state] = result
        return result

    def _half(self, pivot, end):
        """Fold between an interior block boundary and one exact endpoint."""
        w = self.step
        middle = pivot * w
        right = end > middle
        sides = self.arms.get(pivot)
        if sides is None:
            # Two lists of aligned folds followed by two last exact endpoints.
            sides = self.arms[pivot] = [[], [], None, None]
        prev = sides[2 + right]
        join = self.join
        if prev is not None and 0 < (end - prev[0] if right else prev[0] - end) <= w:
            # Outward motion needs only the newly exposed strip.
            if right:
                value = join(prev[1], self._read(prev[0], end, 0)[1])
            else:
                value = join(self._read(end, prev[0], 0)[1], prev[1])
        elif self.volume >= 0:
            # During probation pay just one scan per side. Both exact halves
            # are immediately reusable, without materializing smaller blocks.
            value = self._read(min(end, middle), max(end, middle), 0)[1]
        else:
            full, rest = divmod(abs(end - middle), w)
            arm = sides[right]
            while len(arm) < full:
                block = pivot + len(arm) if right else pivot - 1 - len(arm)
                x = self._part(block, 1, 0)[1]
                if arm:
                    x = join(arm[-1], x) if right else join(x, arm[-1])
                arm.append(x)
            if rest:
                start = end - rest if right else end
                value = self._read(start, start + rest, 0)[1]
                if full:
                    aligned = arm[full - 1]
                    value = join(aligned, value) if right else join(value, aligned)
            else:
                value = arm[full - 1]
        sides[2 + right] = end, value
        self.edges[end] = pivot, value
        return value

    def _static(self, lo, hi):
        w = self.step
        first, last = lo // w, (hi - 1) // w
        bit = (first ^ last).bit_length() - 1
        pivot = (last >> bit) << bit
        a, b = self.edges.get(lo), self.edges.get(hi)
        left = a[1] if a is not None and a[0] == pivot else self._half(pivot, lo)
        right = b[1] if b is not None and b[0] == pivot else self._half(pivot, hi)
        if len(self.edges) > max(512, 4 * self.blocks):
            self.edges.clear()
        return 0, self.join(left, right)

    def _reuse(self, lo, hi):
        # Charge for partial queries only. Require evidence of overlap before
        # filling arrays of aligned partial folds. Stop counting once admitted.
        if self.volume < 0:
            return True
        if not self.volume and not self.tree and type(self.data) is tuple:
            self._layout(max(1, self.width // 2))
        self.low = min(self.low, lo)
        self.high = max(self.high, hi)
        self.volume += hi - lo
        if 4 * self.volume >= 5 * (self.high - self.low):
            self.volume = -1
        return self.volume < 0 or (not self.tree and type(self.data) is tuple)

    def _ordered(self, lo, hi, state):
        """Pass state forward across the canonical aligned cover."""
        w = self.step
        first = (lo + w - 1) // w
        stop = hi // w
        result = None
        if lo < first * w:
            result = self._read(lo, first * w, state)
            state = result[0]
        while first < stop:
            size = 1 << ((stop - first).bit_length() - 1)
            if first:
                size = min(size, first & -first)
            part = self._part(first, size, state)
            state = part[0]
            result = part if result is None else (state, self.join(result[1], part[1]))
            first += size
        if stop * w < hi:
            state, suffix = self._read(stop * w, hi, state)
            result = state, self.join(result[1], suffix)
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        if hi - lo < 2 * self.step:
            result = self._read(lo, hi, state)
        else:
            if lo == 0 and hi == self.n:
                result = (self._part(0, self.capacity, state) if self.started
                          else self._read(lo, hi, state))
            elif self.single and self._reuse(lo, hi):
                result = self._static(lo, hi)
            elif not self.started:
                result = self._read(lo, hi, state)
            else:
                result = self._ordered(lo, hi, state)
            self.started = True
        if len(self.recent) >= 256:
            self.recent.clear()
        self.recent[key] = result
        return result

    def _power(self, index, columns, state, bit):
        """Grow a state's column of powers only as far as demanded."""
        column = columns.get(state)
        if column is None:
            column = columns[state] = [self.scan((self.data[index],), index, state)]
            self.created += 1
        while len(column) <= bit:
            mid, left = column[-1]
            end, right = self._power(index, columns, mid, len(column) - 1)
            column.append((end, self.join(left, right)))
            self.created += 1
        return column[bit]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = index, count, state
        hit = self.runs.get(key)
        if hit is not None:
            return hit
        columns = self.powers.get(index)
        if columns is None:
            columns = self.powers[index] = {}
        bit = count.bit_length() - 1
        result = self._power(index, columns, state, bit)
        count -= 1 << bit
        while count:
            bit = count.bit_length() - 1
            end, part = self._power(index, columns, result[0], bit)
            result = end, self.join(result[1], part)
            count -= 1 << bit
        if len(self.runs) >= 256:
            self.runs.clear()
        self.runs[key] = result
        if self.created > self.power_limit:
            self.powers.clear()
            self.created = 0
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            self.data[pos] = value
            dirty.add(pos // self.step)
            self.powers.pop(pos, None)
        if not dirty:
            return
        self.runs.clear()
        self._forget_ranges()
        if 2 * len(dirty) >= self.blocks:
            self.tree.clear()
            self.started = False
        elif self.tree:
            for block in dirty:
                key = self.capacity + block
                while key in self.tree:
                    del self.tree[key]
                    key //= 2
