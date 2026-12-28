"""Adaptive interval folds for valid immutable inputs and pure callbacks."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Editable:
    """Balanced reduction of one repeatedly edited interval."""

    __slots__ = ("lo", "hi", "count", "nodes")

    def __init__(self, lo, hi, count):
        self.lo = lo
        self.hi = hi
        self.count = count
        self.nodes = [None] * (2 * count)

    def invalidate(self, pos):
        if self.lo <= pos < self.hi:
            node = self.count + (pos - self.lo) * self.count // (self.hi - self.lo)
            while node and self.nodes[node] is not None:
                self.nodes[node] = None
                node >>= 1

    def read(self, engine, node=1):
        found = self.nodes[node]
        if found is not None:
            return found
        size = self.count
        if node >= size:
            # ceil(j * length / size) gives the first item in leaf j.
            length = self.hi - self.lo
            a = self.lo + ((node - size) * length + size - 1) // size
            b = self.lo + ((node - size + 1) * length + size - 1) // size
            found = engine._raw(a, b, 0)
        else:
            left = self.read(engine, 2 * node)
            right = self.read(engine, 2 * node + 1)
            found = 0, engine.join(left[1], right[1])
        self.nodes[node] = found
        return found


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.single = states == 1
        self.grain = max(8, width)
        self.leaf = max(self.grain, 2 * width)
        self.limit = max(1024, 8 * (1 + len(items) // self.grain))
        self.jump_limit = max(16384, 128 * states)
        self.clear()

    def _cold(self):
        self.cache = {}
        self.leaves = {}
        self.pivots = {}
        self.stored = self.volume = self.overlap = 0
        self.active = False

    def clear(self):
        self._cold()
        self.last = self.tree = None
        self.pending = 0
        self.jumps = {}

    def _raw(self, lo, hi, state):
        if lo == 0 and hi == len(self.data):
            return self.scan(tuple(self.data), 0, state)
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _grow(self, side, pivot, length, backwards):
        """Extend one suffix or prefix list outward, reusing shared blocks."""
        self.stored += length - len(side)
        w = self.grain
        for i in range(len(side), length):
            block = pivot - i - 1 if backwards else pivot + i
            pair = self.leaves.get(block)
            if pair is None:
                pair = self._raw(block * w, (block + 1) * w, 0)
                self.leaves[block] = pair
            value = pair[1]
            if i:
                if backwards:
                    value = self.join(value, side[-1])
                else:
                    value = self.join(side[-1], value)
            side.append(value)

    def _middle(self, a, b, state):
        # The core has at least two whole blocks. Split at the highest
        # differing bit of the first and last block numbers.
        key = a, b, state
        found = self.cache.get(key)
        if found is not None:
            return found
        if self.active and self.single:
            first = a // self.grain
            end = b // self.grain
            shift = (first ^ (end - 1)).bit_length() - 1
            pivot = ((end - 1) >> shift) << shift
            sides = self.pivots.get(pivot)
            if sides is None:
                sides = self.pivots[pivot] = ([], [])
            left, right = sides
            lsize, rsize = pivot - first, end - pivot
            if len(left) < lsize:
                self._grow(left, pivot, lsize, True)
            if len(right) < rsize:
                self._grow(right, pivot, rsize, False)
            found = 0, self.join(left[lsize - 1], right[rsize - 1])
            if self.stored > self.limit:
                self.pivots.clear()
                self.stored = 0
        else:
            # Cold or stateful cores retain only the requested forward scan.
            found = self._raw(a, b, state)
        self.cache[key] = found
        return found

    def _edge(self, lo, hi, state):
        key = lo, hi, state
        pair = self.cache.get(key)
        if pair is None:
            pair = self._raw(lo, hi, state)
            self.cache[key] = pair
        return pair

    def _edges(self, lo, hi, state, a, b, middle=None):
        if lo < a:
            q, value = self._edge(lo, a, state)
            if middle is None:
                middle = self._middle(a, b, q)
            q, tail = middle
            value = self.join(value, tail)
        else:
            if middle is None:
                middle = self._middle(a, b, state)
            q, value = middle
        if b < hi:
            q, tail = self._edge(b, hi, q)
            value = self.join(value, tail)
        return q, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        found = self.cache.get(key)
        if found is not None:
            return found
        span = hi - lo
        w = self.grain
        if span >= 3 * w:
            prev, changed = self.last, self.pending
            self.last, self.pending = key, 0
            tree = self.tree
            if tree is not None and lo == tree.lo and hi == tree.hi:
                found = tree.read(self)
            elif changed and self.single and prev == key:
                # A sparse edit followed by the same request justifies
                # keeping a balanced reduction over that interval alone.
                blocks = span // self.leaf
                if blocks >= 2 and 2 * changed <= blocks:
                    self.tree = _Editable(lo, hi, 1 << (blocks.bit_length() - 1))
                    found = self.tree.read(self)
            elif not changed and prev is not None:
                x, y, _ = prev
                if self.single and lo <= x and y <= hi and span - (y - x) <= 2 * w:
                    old = self.cache.get(prev)
                    if old is not None:
                        found = self._edges(lo, hi, state, x, y, old)
                if found is None and not self.active:
                    self.overlap += max(0, min(y, hi) - max(x, lo))
            if found is None:
                if not self.active:
                    self.volume += span
                    self.active = 2 * self.overlap >= span or self.volume > len(self.data)
                if self.active:
                    found = self._edges(lo, hi, state, lo + (-lo % w), hi - hi % w)
                elif self.single and span >= 4 * w and span < len(self.data):
                    # Seed one strictly interior core with a single scan.
                    # Small inward shifts can then hit before any index setup.
                    a = lo + w - lo % w
                    b = hi - 1 - (hi - 1) % w
                    found = self._edges(lo, hi, state, a, b)
        if found is None:
            found = self._raw(lo, hi, state)
        if len(self.cache) >= 1024:
            self.cache.clear()
        self.cache[key] = found
        return found

    def _power(self, index, count, state):
        key = index, count, state
        pair = self.jumps.get(key)
        if pair is None:
            if count == 1:
                pair = self.scan((self.data[index],), index, state)
            else:
                size = 1 << ((count - 1).bit_length() - 1)
                q, left = self._power(index, size, state)
                r, right = self._power(index, count - size, q)
                pair = r, self.join(left, right)
            self.jumps[key] = pair
        return pair

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        result = self._power(index, count, state)
        if len(self.jumps) > self.jump_limit:
            self.jumps.clear()
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        tree = self.tree
        if tree is not None and len(edits) * 2 > tree.count:
            self.tree = tree = None
        changed = 0
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            self.data[pos] = value
            changed += 1
            if tree is not None:
                tree.invalidate(pos)
        if changed:
            self.pending = min(len(self.data), self.pending + changed)
            self._cold()
            self.jumps.clear()
