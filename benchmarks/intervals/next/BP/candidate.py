"""Lazy interval reductions with a second partition for recurring scattered edits."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _View:
    __slots__ = ("answer", "dirty", "previous", "parts")

    def __init__(self, answer):
        self.answer = answer
        self.dirty = self.previous = self.parts = None


def _partition(lo, hi, points):
    """Separate runs of mutable positions from stable gaps."""
    parts = []
    cursor = lo
    for p in sorted(points):
        if p > cursor:
            parts.append((cursor, p, {}))
        if parts and parts[-1][2] is None:
            parts[-1] = (parts[-1][0], p + 1, None)
        else:
            parts.append((p, p + 1, None))
        cursor = p + 1
    if cursor < hi:
        parts.append((cursor, hi, {}))
    return parts


class _Engine:
    __slots__ = ("data", "n", "scan", "join", "unit", "width", "capacity",
                 "multi", "bucket", "nodes", "views", "powers", "rows", "row_limit")

    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.unit = scan, join, identity
        self.width = width
        blocks = (self.n + width - 1) // width
        self.capacity = 1 << max(0, blocks - 1).bit_length()
        self.multi = states > 1
        # Allow more input states per node on small trees without giving
        # up linear space when the number of leaves is large.
        self.bucket = max(4, 8192 // self.capacity)
        self.row_limit = max(512, 2 * states)
        self.clear()

    def clear(self):
        self.nodes = {}
        self.views = {}
        self.powers = {}
        self.rows = 0

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _node(self, key, lo, span, state):
        entry = self.nodes.get(key)
        if entry is not None:
            if not self.multi:
                return entry
            hit = entry.get(state)
            if hit is not None:
                return hit
        if span == self.width:
            result = self._raw(lo, lo + span, state)
        else:
            half = span // 2
            result = self._node(2 * key, lo, half, state)
            if lo + half < self.n:
                end, value = self._node(2 * key + 1, lo + half, half, result[0])
                result = end, self.join(result[1], value)
        if self.multi:
            if entry is None or len(entry) >= self.bucket:
                entry = self.nodes[key] = {}
            entry[state] = result
        else:
            self.nodes[key] = result
        return result

    def _range(self, lo, hi, state):
        w = self.width
        if hi - lo < 2 * w:
            return self._raw(lo, hi, state)
        if not lo and hi == self.n:
            return self._node(1, 0, self.capacity * w, state)
        block = (lo + w - 1) // w
        stop = hi // w
        result = None
        if block * w > lo:
            result = self._raw(lo, block * w, state)
            state = result[0]
        while block < stop:
            level = (stop - block).bit_length() - 1
            if block:
                level = min(level, (block & -block).bit_length() - 1)
            key = (self.capacity + block) >> level
            pair = self._node(key, block * w, w << level, state)
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
            block += 1 << level
        if stop * w < hi:
            end, value = self._raw(stop * w, hi, state)
            result = end, self.join(result[1], value)
        return result

    def _stitch(self, parts, state, extra):
        result = None
        j = 0
        for lo, hi, saved in parts:
            if saved is None:
                pair = self._raw(lo, hi, state)
            else:
                if extra and j < len(extra) and extra[j] < hi:
                    saved.clear()
                    j = bisect_left(extra, hi, j)
                pair = saved.get(state)
                if pair is None:
                    pair = self._range(lo, hi, state)
                    if len(saved) == 4:
                        saved.clear()
                    saved[state] = pair
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
        return result

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.unit
        if hi - lo < self.width:
            return self._raw(lo, hi, state)
        key = lo, hi, state
        view = self.views.get(key)
        if view is None:
            result = self._range(lo, hi, state)
            if len(self.views) == 32:
                del self.views[next(iter(self.views))]
            self.views[key] = _View(result)
            return result
        dirty = view.dirty
        if dirty is None:
            return view.answer

        # Learn from two revisions. Occasional unrelated edits invalidate
        # only the gaps containing them, including every saved input state.
        old = view.previous
        extra = None
        if view.parts is not None:
            if not dirty <= old:
                extra = sorted(dirty - old)
                if 2 * len(extra) > len(dirty):
                    view.previous, view.parts = dirty, None
        else:
            common = old & dirty if old else None
            if common and 2 * len(common) >= max(len(old), len(dirty)):
                view.previous = common
                view.parts = _partition(lo, hi, view.previous)
            else:
                view.previous = dirty
        if view.parts is None:
            view.answer = self._range(lo, hi, state)
        else:
            view.answer = self._stitch(view.parts, state, extra)
        view.dirty = None
        return view.answer

    def replace(self, edits):
        if not edits:
            return
        changed = []
        data = self.data
        for i, item in dict(edits).items():
            if data[i] is item:
                continue
            if type(data) is tuple:
                self.data = data = list(data)
            data[i] = item
            changed.append(i)
            if self.powers:
                self.rows -= len(self.powers.pop(i, ()))
        if not changed:
            return

        changed.sort()
        if self.nodes:
            last = -1
            for i in changed:
                leaf = self.capacity + i // self.width
                if leaf != last:
                    last = node = leaf
                    while node and self.nodes.pop(node, None) is not None:
                        node >>= 1

        # A single binary search per endpoint also covers disjoint edit bands.
        for key, view in tuple(self.views.items()):
            lo, hi, _ = key
            if changed[0] >= hi or changed[-1] < lo:
                continue
            a = bisect_left(changed, lo)
            b = bisect_left(changed, hi, a)
            if a == b:
                continue
            budget = min(64, (hi - lo) // 16)
            if b - a > budget:
                del self.views[key]
                continue
            if view.dirty is None:
                view.dirty = set()
            view.dirty.update(changed[a:b])
            if len(view.dirty) > budget:
                del self.views[key]

    def _power(self, index, rows, state, level):
        # Each row grows only up to the highest requested power for this state.
        row = rows.get(state)
        if row is None:
            row = rows[state] = [self.scan((self.data[index],), index, state)]
            self.rows += 1
        while len(row) <= level:
            mid, left = row[-1]
            depth = len(row) - 1
            other = rows.get(mid)
            if other is None or len(other) <= depth:
                end, right = self._power(index, rows, mid, depth)
            else:
                end, right = other[depth]
            row.append((end, self.join(left, right)))
        return row[level]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        rows = self.powers.get(index)
        if rows is None:
            rows = self.powers[index] = {}
        result = None
        while count:
            level = count.bit_length() - 1
            row = rows.get(state)
            if row is None or len(row) <= level:
                pair = self._power(index, rows, state, level)
            else:
                pair = row[level]
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
            count -= 1 << level
        if self.rows > self.row_limit:
            self.powers.clear()
            self.rows = 0
        return result
