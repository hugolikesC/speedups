"""Lazy interval summaries sharing the two sides of a dyadic cut."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Cut:
    __slots__ = ("left", "right", "previous")

    def __init__(self):
        self.left = {}
        self.right = {}
        self.previous = -1


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.single = states == 1
        self.width = width
        self.grain = max(1, width // 4)
        self.grains = (self.n + self.grain - 1) // self.grain
        self.blocks = (self.n + width - 1) // width
        self.pad = 1 << (max(1, self.blocks) - 1).bit_length()
        self.budget = max(4096, 8 * self.grains)
        self.power_budget = max(4096, 63 * states)
        self.clear()

    def _forget_ranges(self):
        self.recent = {}
        self.cuts = {}
        self.tiles = {}
        self.entries = 0

    def clear(self):
        self._forget_ranges()
        self.powers = {}
        self.power_count = 0
        self.whole = self.tree = None
        self.sparse = False

    def _read(self, lo, hi, q):
        return self.scan(tuple(self.data[lo:hi]), lo, q)

    def _tile(self, pos, q):
        # Different cuts can request the same full tile.
        row = self.tiles.get(pos)
        if row is None:
            row = self.tiles[pos] = {}
        result = row.get(q)
        if result is None:
            result = row[q] = self._read(pos, pos + self.grain, q)
            self.entries += 1
        return result

    def _suffix(self, cut, lo, mid, q):
        # Approach the cut from the left. Rejoin a known path only at
        # an identical coordinate AND with its original incoming state.
        memo = cut.left
        previous, cut.previous = cut.previous, lo
        key = lo, q
        if not memo:
            result = memo[key] = self._read(lo, mid, q)
            self.entries += 1
            return result
        pos, result = lo, memo.get(key)
        if result is not None:
            return result
        path = []
        while pos < mid:
            end = pos + self.grain - pos % self.grain
            if pos < previous < end:
                end = previous
            step = (self._tile(pos, q) if end - pos == self.grain
                    else self._read(pos, end, q))
            path.append((key, step))
            q, pos = step[0], end
            key = pos, q
            result = memo.get(key)
            if result is not None:
                break
        else:
            key, result = path.pop()
            memo[key] = result
            self.entries += 1
        self.entries += len(path)
        for key, step in reversed(path):
            result = result[0], self.join(step[1], result[1])
            memo[key] = result
        return result

    def _prefix(self, cut, mid, hi, q):
        # Each entry state at the cut gets a growing array of prefix ends.
        branch = cut.right.get(q)
        if branch is None:
            result = self._read(mid, hi, q)
            cut.right[q] = [(q, self.identity)], hi, {hi: result}
            self.entries += 1
            return result
        row, previous, memo = branch
        result = memo.get(hi)
        if result is not None:
            return result
        self.entries += 1
        if 0 < hi - previous <= self.grain:
            old = memo[previous]
            step = self._read(previous, hi, old[0])
            result = step[0], self.join(old[1], step[1])
            memo[hi] = result
            cut.right[q] = row, hi, memo
            return result
        count, extra = divmod(hi - mid, self.grain)
        while len(row) <= count:
            k = len(row) - 1
            step = self._tile(mid + k * self.grain, row[-1][0])
            row.append((step[0], self.join(row[-1][1], step[1])) if k else step)
            self.entries += 1
        result = row[count]
        if extra:
            pos = hi - extra
            step = self._read(pos, hi, result[0])
            result = (step[0], self.join(result[1], step[1])) if pos > mid else step
        memo[hi] = result
        cut.right[q] = row, hi, memo
        return result

    def _repair(self, node, lo, length):
        # A balanced reduction for a single-state whole view after sparse edits.
        result = self.tree[node]
        if result is None:
            if length == self.width:
                result = self._read(lo, lo + length, 0)
            else:
                half = length >> 1
                result = self._repair(2 * node, lo, half)
                if lo + half < self.n:
                    right = self._repair(2 * node + 1, lo + half, half)
                    result = 0, self.join(result[1], right[1])
            self.tree[node] = result
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.single and lo == 0 and hi == self.n:
            if self.whole is None:
                if not self.sparse:
                    self.whole = self._read(0, hi, 0)
                else:
                    if self.tree is None:
                        self.tree = [None] * (2 * self.pad)
                    self.whole = self._repair(1, 0, self.width * self.pad)
            return self.whole
        if hi - lo <= 2 * self.grain:
            return self._read(lo, hi, state)
        key = lo, hi, state
        result = self.recent.get(key)
        if result is not None:
            return result
        a, b = lo // self.grain, (hi - 1) // self.grain
        shift = (a ^ b).bit_length() - 1
        center = (b >> shift) << shift
        cut = self.cuts.get(center)
        if cut is None:
            cut = self.cuts[center] = _Cut()
        mid = center * self.grain
        left = self._suffix(cut, lo, mid, state)
        right = self._prefix(cut, mid, hi, left[0])
        result = right[0], self.join(left[1], right[1])
        if self.entries > self.budget:
            self._forget_ranges()
        elif len(self.recent) >= 64:
            self.recent.clear()
        self.recent[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        changed = set()
        small = set()
        for i, value in edits:
            if self.data[i] is value:
                continue
            self.data[i] = value
            self.powers.pop(i, None)
            changed.add(i // self.width)
            if self.cuts:
                small.add(i // self.grain)
        if not changed:
            return
        self.recent.clear()
        self.whole = None
        self.sparse = 2 * len(changed) < self.blocks
        if not self.sparse:
            self.tree = None
        elif self.tree is not None:
            for b in changed:
                node = self.pad + b
                while node and self.tree[node] is not None:
                    self.tree[node] = None
                    node >>= 1

        if small and 2 * len(small) >= self.grains:
            self._forget_ranges()
        else:
            for b in small:
                self.tiles.pop(b * self.grain, None)
                # Every cut whose range can include b is a dyadic ancestor.
                size = 1
                while size < self.grains:
                    center = (b & -(2 * size)) + size
                    cut = self.cuts.get(center)
                    if cut is not None:
                        if b < center:
                            cut.left.clear()
                            cut.previous = -1
                        else:
                            cut.right.clear()
                    size <<= 1

    def _lift(self, index, rows, q, k):
        # A row stores consecutive powers of one fixed-position operation.
        row = rows.get(q)
        if row is None:
            row = rows[q] = [self.scan((self.data[index],), index, q)]
            self.power_count += 1
        while len(row) <= k:
            mid, value = row[-1]
            next_row = rows.get(mid)
            if next_row is None or len(next_row) < len(row):
                other = self._lift(index, rows, mid, len(row) - 1)
            else:
                other = next_row[len(row) - 1]
            row.append((other[0], self.join(value, other[1])))
            self.power_count += 1
        return row[k]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        group = self.powers.get(index)
        if group is None:
            group = self.powers[index] = {}, {}
        rows, ends = group
        requested = count
        previous = ends.get(state)
        if previous is not None and count == previous[0]:
            return previous[1]
        # An earlier end is useful only if the extension takes fewer joins.
        if (previous is not None and previous[0] < count and
                1 + (count - previous[0]).bit_count() < count.bit_count()):
            result = previous[1]
            count -= previous[0]
        else:
            k = count.bit_length() - 1
            row = rows.get(state)
            result = (row[k] if row is not None and k < len(row)
                      else self._lift(index, rows, state, k))
            count ^= 1 << k
        while count:
            k = count.bit_length() - 1
            row = rows.get(result[0])
            other = (row[k] if row is not None and k < len(row)
                     else self._lift(index, rows, result[0], k))
            result = other[0], self.join(result[1], other[1])
            count ^= 1 << k
        ends[state] = requested, result
        if self.power_count > self.power_budget:
            self.powers.clear()
            self.power_count = 0
        return result
