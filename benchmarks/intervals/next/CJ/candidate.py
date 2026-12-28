"""Online ordered reductions with deferred repairs for a recurring edit region."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.base = base
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.requested_width, self.states = width, states
        self.blank = object()
        self.clear()

    def clear(self):
        self.fallback = None
        self.powers = {}
        self.ladders = 0
        self.repeats = {}
        self._reset(1)

    def _layout(self, width):
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.start = 1 << max(0, self.blocks - 1).bit_length()

    def _reset(self, delay):
        self._layout(self.requested_width)
        self.full = self.tree = self.sides = None
        self.delay = delay
        self.volume = 0
        self.recent = {}
        self.dirty, self.points = set(), set()
        self.last_dirty = self.last_points = None

    def replace(self, edits):
        if not edits:
            return
        if self.fallback is not None:
            self.fallback.replace(edits)
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        track = self.states == 1 and (self.tree is not None or self.delay == 0)
        changed = False
        dirty, points = self.dirty, self.points
        # Collapse overwrites by integer position, never by item value.
        for i, item in (edits if len(edits) == 1 else dict(edits).items()):
            if data[i] is item:
                continue
            data[i] = item
            changed = True
            if self.powers:
                self.ladders -= len(self.powers.pop(i, ()))
            if track:
                if len(points) < 17:
                    points.add(i)
                dirty.add(i // self.width)
                if 2 * len(dirty) >= self.blocks:
                    self._reset(2)
                    track = False
        if changed:
            self.repeats.clear()
            self.recent.clear()
            self.volume = 0
            self.full = None

    def _build(self):
        first, width = self.start, self.width
        scan, join, data = self.scan, self.join, self.data
        tree = [self.blank] * (2 * first)
        for block, lo in enumerate(range(0, self.n, width)):
            tree[first + block] = scan(tuple(data[lo:lo + width]), lo, 0)[1]
        end = first + self.blocks
        while first > 1:
            for i in range(first, end - 1, 2):
                tree[i >> 1] = join(tree[i], tree[i + 1])
            if end & 1:
                tree[end >> 1] = tree[end - 1]
            first >>= 1
            end = (end + 1) >> 1
        self.tree = tree
        self._clean()

    def _clean(self):
        if 4 * len(self.dirty) <= self.blocks and len(self.dirty) <= 16:
            self.last_dirty, self.last_points = self.dirty, self.points
        else:
            self.last_dirty = self.last_points = None
        self.dirty, self.points = set(), set()
        self.sides = None

    def _repair(self):
        # Process each affected parent once, stopping on identical objects.
        tree, width = self.tree, self.width
        join, blank = self.join, self.blank
        parents = set()
        try:
            for block in self.dirty:
                lo = block * width
                node = self.start + block
                v = self.scan(tuple(self.data[lo:lo + width]), lo, 0)[1]
                if v is not tree[node]:
                    tree[node] = v
                    parents.add(node >> 1)
            while len(parents) > 1:
                work, parents = parents, set()
                for node in work:
                    i = node << 1
                    a, b = tree[i], tree[i + 1]
                    v = a if b is blank else join(a, b)
                    if v is not tree[node]:
                        tree[node] = v
                        if node > 1:
                            parents.add(node >> 1)
            # After the paths meet, the remaining ancestors form one chain.
            node = parents.pop() if parents else 0
            while node:
                i = node << 1
                a, b = tree[i], tree[i + 1]
                v = a if b is blank else join(a, b)
                if v is tree[node]:
                    break
                tree[node] = v
                node >>= 1
        except BaseException:
            self._reset(1)
            raise
        self._clean()

    def _range(self, lo, hi):
        """Stateless fold. The tree must be current on contained whole leaves."""
        if lo == hi:
            return self.identity
        w = self.width
        first = (lo + w - 1) // w
        stop = self.blocks if hi == self.n else hi // w
        if first >= stop:
            return self.scan(tuple(self.data[lo:hi]), lo, 0)[1]
        join, tree, blank = self.join, self.tree, self.blank
        left = right = blank
        if lo < first*w:
            left = self.scan(tuple(self.data[lo:first*w]), lo, 0)[1]
        if stop*w < hi:
            right = self.scan(tuple(self.data[stop*w:hi]), stop*w, 0)[1]
        i, j = first + self.start, stop + self.start
        while i < j:
            if i & 1:
                left = tree[i] if left is blank else join(left, tree[i])
                i += 1
            if j & 1:
                j -= 1
                right = tree[j] if right is blank else join(tree[j], right)
            i >>= 1
            j >>= 1
        if left is blank:
            return right
        return left if right is blank else join(left, right)

    def _gaps(self, exact):
        # No complete dirty leaf is contained in a gap. The two partial edges
        # of a gap, if any, come directly from the current data.
        size, keys = (1, self.points) if exact else (self.width, self.dirty)
        runs = []
        for key in sorted(keys):
            lo = key * size
            hi = min(self.n, lo + size)
            if runs and runs[-1][1] == lo:
                runs[-1] = runs[-1][0], hi
            else:
                runs.append((lo, hi))
        parts, end = [], 0
        for lo, hi in runs:
            gap = self._range(end, lo) if end < lo else self.blank
            parts.append((gap, lo, hi))
            end = hi
        tail = self._range(end, self.n) if end < self.n else self.blank
        return exact, parts, tail

    def _local(self):
        # Track at most 16 exact cells. An extra marker detects overflow.
        exact = (len(self.points) <= min(16, 2 * len(self.dirty))
                 and self.points == self.last_points)
        if self.sides is None or self.sides[0] != exact:
            self.sides = self._gaps(exact)
        _, parts, tail = self.sides
        join, blank, value = self.join, self.blank, self.blank
        for gap, lo, hi in parts:
            changed = self.scan(tuple(self.data[lo:hi]), lo, 0)[1]
            piece = changed if gap is blank else join(gap, changed)
            value = piece if value is blank else join(value, piece)
        # Dirty sets survive this shortcut until the tree is actually repaired.
        return 0, value if tail is blank else join(value, tail)

    def _whole(self):
        if self.tree is None:
            if self.delay or self.blocks < 4:
                if self.delay:
                    self.delay -= 1
                return self.scan(tuple(self.data), 0, 0)
            self._build()
        elif self.dirty:
            if self.dirty == self.last_dirty:
                return self._local()
            self._repair()
        return 0, self.tree[1]

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.states != 1:
            # Incoming states can change the entire suffix after an edit.
            if self.fallback is None:
                self.fallback = self.base(tuple(self.data), self.scan, self.join,
                                          self.identity, width=self.width, states=self.states)
            return self.fallback.query(lo, hi, state)
        if lo == 0 and hi == self.n:
            if self.full is None:
                self.full = self._whole()
            return self.full
        size = hi - lo
        if size < self.width:
            return self.scan(tuple(self.data[lo:hi]), lo, 0)
        key = lo, hi
        result = self.recent.get(key)
        if result is not None:
            return result
        if self.tree is None:
            self.volume += size
            if self.volume >= 3 * self.n and self.blocks >= 4:
                # Many partial ranges before any full scan or write. Spend
                # more on construction to reduce future unaligned edges.
                if self.delay and type(self.data) is tuple:
                    self._layout((self.width + 3) // 4)
                self._build()
        if self.tree is None or len(self.dirty) * self.width >= size:
            result = self.scan(tuple(self.data[lo:hi]), lo, 0)
        else:
            if self.dirty:
                first = (lo + self.width - 1) // self.width
                stop = self.blocks if hi == self.n else hi // self.width
                if any(first <= b < stop for b in self.dirty):
                    self._repair()
            result = 0, self._range(lo, hi)
        if len(self.recent) >= 64:
            self.recent.clear()
        self.recent[key] = result
        return result

    def _extend(self, index, cache, state, level):
        row = cache.get(state)
        if row is None:
            row = [self.scan((self.data[index],), index, state)]
            cache[state] = row
            self.ladders += 1
        while len(row) <= level:
            k = len(row) - 1
            middle, left = row[k]
            other = cache.get(middle)
            if other is None or len(other) <= k:
                other = self._extend(index, cache, middle, k)
            end, right = other[k]
            row.append((end, self.join(left, right)))
        return row

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = index, count, state
        result = self.repeats.get(key)
        if result is not None:
            return result
        if self.ladders > max(512, 2 * self.states):
            self.powers.clear()
            self.ladders = 0
        cache = self.powers.get(index)
        if cache is None:
            cache = self.powers[index] = {}
        while count:
            k = count.bit_length() - 1
            row = cache.get(state)
            if row is None or len(row) <= k:
                row = self._extend(index, cache, state, k)
            pair = row[k]
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
            count -= 1 << k
        if len(self.repeats) >= 128:
            self.repeats.clear()
        self.repeats[key] = result
        return result
