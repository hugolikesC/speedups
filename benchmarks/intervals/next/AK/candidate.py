"""Demand-driven reuse of exact intervals, pivot fragments and repeated steps."""

from functools import lru_cache


class _Source:
    def __init__(self, items, scan, join, identity):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity

    def read(self, lo, hi, state):
        data = self.data
        piece = data if lo == 0 and hi == len(data) else data[lo:hi]
        return self.scan(tuple(piece), lo, state)


class _Repair:
    """One frequently edited interval. Retain the last input state at each node."""

    def __init__(self, source, lo, hi, width):
        self.source = source
        self.lo, self.hi = lo, hi
        self.width = width
        blocks = (hi - lo + width - 1) // width
        self.bottom = 1 << (blocks - 1).bit_length()
        self.nodes = [None] * (2 * self.bottom)

    def invalidate(self, pos):
        if self.lo <= pos < self.hi:
            i = self.bottom + (pos - self.lo) // self.width
            while i and self.nodes[i] is not None:
                self.nodes[i] = None
                i >>= 1

    def get(self, i, start, size, state):
        entry = self.nodes[i]
        if entry is not None and entry[0] == state:
            return entry[1]
        if i >= self.bottom:
            pair = self.source.read(start, min(self.hi, start + size), state)
        else:
            half = size >> 1
            pair = self.get(2 * i, start, half, state)
            if start + half < self.hi:
                q, b = self.get(2 * i + 1, start + half, half, pair[0])
                pair = q, self.source.join(pair[1], b)
        self.nodes[i] = state, pair
        return pair


class _Work:
    def __init__(self, source, width, states):
        self.src = source
        self.width = max(16, width)
        self.pieces = lru_cache(maxsize=2048)(source.read)
        self.limit = max(8192, 63 * states)
        self.clear()

    def _restart(self):
        self.pieces.cache_clear()
        self.sample = 16
        self.hits = 0

    def clear(self):
        self._restart()
        self.tree = self.last = self.proposal = None
        self.powers = {}
        self.entries = 0

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.src.identity
        width = self.width
        if length < width // 2:
            src = self.src
            return src.scan(tuple(src.data[lo:hi]), lo, state)

        if length >= 2 * width:
            self.last = lo, hi
            if self.proposal == self.last:
                self.tree = _Repair(self.src, lo, hi, width)
                self.proposal = None
            tree = self.tree
            if tree is not None and tree.lo == lo and tree.hi == hi:
                return tree.get(1, lo, width * tree.bottom, state)
        if lo == 0 and hi == len(self.src.data):
            return self.src.read(lo, hi, state)

        # Measure structural reuse in groups of 32 fragment requests.
        # Keep exact-response caching active while bypassing weak splits.
        if self.sample <= 0:
            if self.sample == 0:
                hits = self.pieces.cache_info().hits
                self.sample = 16 if hits - self.hits >= 8 else -64
                self.hits = hits
            if self.sample < 0:
                self.sample += 1
                if not self.sample:
                    self.sample = 16
                return self.src.read(lo, hi, state)
        self.sample -= 1

        # The highest differing bit places a common cut inside nearby ranges.
        # Long requests round the interior inward to share more endpoints.
        a, b = lo, hi
        if length >= 4 * width:
            a = (lo + width - 1) // width * width
            b = hi // width * width
        bit = 1 << ((a ^ (b - 1)).bit_length() - 1)
        pivot = (b - 1) & -bit

        if lo == a:
            state, value = self.pieces(a, pivot, state)
        else:
            state, value = self.src.read(lo, a, state)
            state, part = self.pieces(a, pivot, state)
            value = self.src.join(value, part)
        state, part = self.pieces(pivot, b, state)
        value = self.src.join(value, part)
        if hi != b:
            state, part = self.src.read(b, hi, state)
            value = self.src.join(value, part)
        return state, value

    def _power(self, memo, index, exponent, state):
        key = exponent, state
        pair = memo.get(key)
        if pair is None:
            if exponent == 0:
                pair = self.src.read(index, index + 1, state)
            else:
                q, a = self._power(memo, index, exponent - 1, state)
                r, b = self._power(memo, index, exponent - 1, q)
                pair = r, self.src.join(a, b)
            memo[key] = pair
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.src.identity
        memo = self.powers.get(index)
        if memo is None:
            memo = self.powers[index] = {}
        before = len(memo)
        level = count.bit_length() - 1
        pair = self._power(memo, index, level, state)
        count -= 1 << level
        while count:
            level = count.bit_length() - 1
            q, b = self._power(memo, index, level, pair[0])
            pair = q, self.src.join(pair[1], b)
            count -= 1 << level
        self.entries += len(memo) - before
        if self.entries > self.limit:
            self.powers.clear()
            self.entries = 0
        return pair

    def edit(self, edits):
        data = self.src.data
        if type(data) is tuple:
            data = self.src.data = list(data)
        lo, hi = self.last or (0, 0)
        blocks = set()
        changed = False
        for index, value in edits:
            if data[index] is value:
                continue
            data[index] = value
            changed = True
            if lo <= index < hi:
                blocks.add((index - lo) // self.width)
            if self.tree is not None:
                self.tree.invalidate(index)
            if self.powers:
                self.entries -= len(self.powers.pop(index, ()))
        if not changed:
            return False
        self._restart()
        self.proposal = None
        if blocks:
            tracked = self.tree is not None and (self.tree.lo, self.tree.hi) == self.last
            if 2 * len(blocks) * self.width < hi - lo:
                if not tracked:
                    self.proposal = self.last
            elif tracked:
                self.tree = None
        return True


class _Engine:
    def __init__(self, work):
        # Each cached bound method owns a worker that cannot refer back to
        # this wrapper. Neither callbacks nor their values are cache keys.
        self._work = work
        self.query = lru_cache(maxsize=4096)(work.query)
        self.repeat = lru_cache(maxsize=4096)(work.repeat)

    def replace(self, edits):
        if edits and self._work.edit(edits):
            self.query.cache_clear()
            self.repeat.cache_clear()

    def clear(self):
        self.query.cache_clear()
        self.repeat.cache_clear()
        self._work.clear()


def make(base, items, scan, join, identity, *, width=128, states=1):
    source = _Source(items, scan, join, identity)
    return _Engine(_Work(source, width, states))
