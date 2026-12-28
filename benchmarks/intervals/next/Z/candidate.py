"""Online interval evaluation with demand-driven indexing, for valid calls."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width)


class _Engine:
    __slots__ = ("data", "scan", "join", "unit", "grain", "blocks", "leaves",
                 "small", "hits", "pause", "recent", "previous", "tiles", "pivot", "powers")

    def __init__(self, items, scan, join, identity, width):
        self.data = items
        self.scan, self.join, self.unit = scan, join, identity
        self.grain = max(32, width)
        self.blocks = (len(items) + self.grain - 1) // self.grain
        self.leaves = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.small = {}
        self.hits = self.pause = 0
        self.recent = {}
        self.previous = {}
        self.tiles = {}
        self.pivot = -1
        self.powers = {}

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.unit
        if size < 4 * self.grain:
            # Sample one request in sixteen while the exact table is cold.
            if self.pause:
                self.pause -= 1
                if self.pause & 15:
                    return self.scan(tuple(self.data[lo:hi]), lo, state)
            key = lo, hi, state
            hit = self.small.get(key)
            if hit is not None:
                self.pause = 0
                if self.hits < 4:
                    self.hits += 1
                return hit
            pair = self.scan(tuple(self.data[lo:hi]), lo, state)
            if len(self.small) == 64:
                self.small.clear()
                self.pause = 192 if self.hits < 4 else 0
                self.hits = 0
            self.small[key] = pair
            return pair

        key = lo, hi, state
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        pair = self._wide(lo, hi, state)
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def _scan(self, lo, hi, state):
        data = self.data
        piece = data if lo == 0 and hi >= len(data) else data[lo:hi]
        return self.scan(tuple(piece), lo, state)

    def _wide(self, lo, hi, state):
        # At this scale a request spans four to eight tile lengths.
        level = ((hi - lo) // self.grain).bit_length() - 3
        span = self.grain << level
        first = (lo + span - 1) // span
        stop = (hi + span - 1) // span if hi == len(self.data) else hi // span
        prev = self.previous.get(level)
        self.previous[level] = first, stop, state

        # Demand two shared whole tiles before incurring split and join costs.
        if (prev is None or prev[2] != state or
                first + 2 > prev[1] or prev[0] + 2 > stop):
            return self._scan(lo, hi, state)

        base = self.leaves >> level
        start = first * span
        if start > lo:
            state, total = self._scan(lo, start, state)
        else:
            state, total = self._tile(base + first, start, span, state)
            first += 1
        for i in range(first, stop):
            state, part = self._tile(base + i, i * span, span, state)
            total = self.join(total, part)
        if stop * span < hi:
            state, part = self._scan(stop * span, hi, state)
            total = self.join(total, part)
        return state, total

    def _tile(self, node, start, span, state):
        entry = self.tiles.get(node)
        if entry is not None and entry[0] == state:
            return entry[1]
        # Refine invalidated tiles. For one dirty block, isolate that
        # block down to the minimum granularity on its first reuse.
        if (entry is None and span > self.grain and
                (node in self.tiles or start <= self.pivot < start + span)):
            half = span // 2
            pair = self._tile(2 * node, start, half, state)
            mid = start + half
            if mid < len(self.data):
                out, part = self._tile(2 * node + 1, mid, half, pair[0])
                pair = out, self.join(pair[1], part)
        else:
            pair = self._scan(start, start + span, state)
        self.tiles[node] = state, pair
        return pair

    def _power(self, index, rows, state, level):
        # Each row grows only as high as needed, always at the same offset.
        row = rows.get(state)
        if row is None:
            row = [self.scan((self.data[index],), index, state)]
            rows[state] = row
        while len(row) <= level:
            mid, left = row[-1]
            k = len(row) - 1
            right = rows.get(mid)
            if right is None or len(right) <= k:
                end, part = self._power(index, rows, mid, k)
            else:
                end, part = right[k]
            row.append((end, self.join(left, part)))
        return row[level]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        # Negative first components keep these keys disjoint from ranges.
        key = ~index, count, state
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        rows = self.powers.get(index)
        if rows is None:
            if len(self.powers) == 32:
                self.powers.clear()
            rows = self.powers[index] = {}
        level = count.bit_length() - 1
        out, value = self._power(index, rows, state, level)
        count -= 1 << level
        while count:
            level = count.bit_length() - 1
            out, part = self._power(index, rows, out, level)
            value = self.join(value, part)
            count -= 1 << level
        pair = out, value
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set() if self.previous else None
        for index, value in edits:
            self.data[index] = value
            if dirty is not None:
                dirty.add(index // self.grain)
            if self.powers:
                self.powers.pop(index, None)
        self.recent.clear()
        self.small.clear()
        self.hits = 0
        if dirty is None:
            return
        self.pivot = next(iter(dirty)) * self.grain if len(dirty) == 1 else -1
        if len(dirty) * 2 >= self.blocks:
            self.previous.clear()
            self.tiles.clear()
        elif self.tiles:
            for block in dirty:
                node = self.leaves + block
                # A coarser summary may exist without any children.
                while node:
                    if node in self.tiles:
                        self.tiles[node] = None
                    node >>= 1
