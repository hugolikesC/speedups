"""Online interval reduction with demand-driven indexes for trusted calls."""


class _Spans:
    """On a static snapshot, grow two folds out from each requested split."""

    __slots__ = ("width", "leaves", "splits", "size", "limit")

    def __init__(self, width, n):
        self.width = width
        self.leaves = {}
        self.splits = {}
        self.size = 0
        self.limit = max(256, 8 * ((n + width - 1) // width))

    def _extend(self, side, start, step, last, data, scan, join):
        # Position j holds the fold of j+1 blocks in original source order.
        width, leaves = self.width, self.leaves
        self.size += last + 1 - len(side)
        for j in range(len(side), last + 1):
            block = start + step * j
            pair = leaves.get(block)
            if pair is None:
                lo = block * width
                pair = scan(tuple(data[lo:lo + width]), lo, 0)
                leaves[block] = pair
            value = pair[1]
            if j:
                value = join(value, side[-1]) if step < 0 else join(side[-1], value)
            side.append(value)

    def query(self, lo, hi, data, scan, join):
        w = self.width
        a = (lo + w - 1) // w
        b = hi // w - 1
        if a >= b:
            return scan(tuple(data[lo:hi]), lo, 0)
        shift = (a ^ b).bit_length() - 1
        mid = (b >> shift) << shift
        pair = self.splits.get(mid)
        if pair is None:
            pair = self.splits[mid] = ([], [])
        left, right = pair
        i, j = mid - 1 - a, b - mid
        if i >= len(left):
            self._extend(left, mid - 1, -1, i, data, scan, join)
        if j >= len(right):
            self._extend(right, mid, 1, j, data, scan, join)
        value = join(left[i], right[j])
        if lo < a * w:
            value = join(scan(tuple(data[lo:a*w]), lo, 0)[1], value)
        end = (b + 1) * w
        if end < hi:
            value = join(value, scan(tuple(data[end:hi]), end, 0)[1])
        if self.size > self.limit:
            self.splits.clear()
            self.size = 0
        return 0, value


def _build(data, width, scan, join):
    row = [scan(tuple(data[i:i+width]), i, 0)[1]
           for i in range(0, len(data), width)]
    levels = [row]
    while len(row) > 1:
        parents = [join(row[i-1], row[i]) for i in range(1, len(row), 2)]
        if len(row) & 1:
            parents.append(row[-1])
        levels.append(parents)
        row = parents
    return levels


def _repair(levels, dirty, data, width, scan, join):
    # Recompute each affected node once. Object reuse proves an unchanged fold.
    row = levels[0]
    if len(dirty) == 1:
        i = next(iter(dirty))
        lo = i * width
        value = scan(tuple(data[lo:lo + width]), lo, 0)[1]
        if value is row[i]:
            return
        row[i] = value
        for parents in levels[1:]:
            j = i & ~1
            i >>= 1
            value = row[j] if j + 1 == len(row) else join(row[j], row[j+1])
            if value is parents[i]:
                return
            parents[i] = value
            row = parents
        return
    up = set()
    for i in dirty:
        lo = i * width
        value = scan(tuple(data[lo:lo + width]), lo, 0)[1]
        if value is not row[i]:
            row[i] = value
            up.add(i >> 1)
    for parents in levels[1:]:
        if not up:
            break
        todo, up = up, set()
        for i in todo:
            j = i * 2
            value = row[j] if j + 1 == len(row) else join(row[j], row[j+1])
            if value is not parents[i]:
                parents[i] = value
                up.add(i >> 1)
        row = parents


class _Engine:
    __slots__ = ("base", "data", "n", "width", "states", "scan", "join", "identity",
                 "blocks", "limit", "full", "dirty", "levels", "spans", "recent",
                 "low", "high", "volume", "aligned", "fallback", "runs", "stored",
                 "__weakref__")

    def __init__(self, base, items, scan, join, identity, width, states):
        self.base = base
        self.data = items
        self.n = len(items)
        self.width = width
        self.states = states
        self.scan = scan
        self.join = join
        self.identity = identity
        self.blocks = (self.n + width - 1) // width
        self.limit = max(16384, 4 * self.blocks, 63 * states)
        self.clear()

    def clear(self):
        self.full = self.dirty = self.levels = None
        self.spans = self.fallback = None
        self.low, self.high, self.volume = self.n, 0, 0
        self.aligned = True
        self.recent = {}
        self.runs = {}
        self.stored = 0

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.states != 1:
            if hi - lo < 2 * self.width:
                return self.scan(tuple(self.data[lo:hi]), lo, state)
            if self.fallback is None:
                self.fallback = self.base(tuple(self.data), self.scan, self.join,
                                          self.identity, width=self.width, states=self.states)
            return self.fallback.query(lo, hi, state)

        if lo == 0 and hi == self.n:
            if self.full is None:
                if self.dirty is None:
                    self.full = self.scan(tuple(self.data), 0, 0)
                else:
                    if self.levels is None:
                        self.levels = _build(self.data, self.width, self.scan, self.join)
                    else:
                        _repair(self.levels, self.dirty, self.data, self.width,
                                self.scan, self.join)
                    self.full = 0, self.levels[-1][0]
                    self.dirty = None
            return self.full

        key = lo, hi
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        size = hi - lo
        if size >= 2 * self.width and self.spans is None:
            self.low = min(lo, self.low)
            self.high = max(hi, self.high)
            self.volume += size
            if lo % self.width or hi % self.width:
                self.aligned = False
            # Require revisits totaling more than a quarter of the hull.
            if 4 * self.volume > 5 * (self.high - self.low):
                # Smaller blocks reduce fringes but cost more to build.
                w = self.width if self.aligned else max(1, self.width // 2)
                self.spans = _Spans(w, self.n)
        if self.spans is not None and size >= 2 * self.width:
            answer = self.spans.query(lo, hi, self.data, self.scan, self.join)
        else:
            answer = self.scan(tuple(self.data[lo:hi]), lo, 0)
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        if 4 * len(edits) >= self.n:
            self.clear()
            for i, value in edits:
                data[i] = value
            return

        dirty = self.dirty
        if dirty is None and self.full is not None:
            dirty = set()
        changed = False
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            changed = True
            if self.runs:
                self.runs.pop(i, None)
            if dirty is not None:
                dirty.add(i // self.width)
        if not changed:
            return
        self.full = self.spans = self.fallback = None
        self.low, self.high, self.volume = self.n, 0, 0
        self.aligned = True
        self.recent.clear()
        if dirty is not None and 2 * len(dirty) >= self.blocks:
            self.levels = dirty = None
        self.dirty = dirty

    def _compose(self, index, bank, lane, state, count, requested=True):
        # Called on a miss. Split off a proper power, using two equal halves
        # for powers of two. Each recursive left or right call is smaller.
        if count == 1:
            pair = self.scan((self.data[index],), index, state)
        else:
            half = 1 << ((count - 1).bit_length() - 1)
            first = lane.get(half)
            if first is None:
                first = self._compose(index, bank, lane, state, half)
            mid, a = first
            other = bank.get(mid)
            if other is None:
                other = bank[mid] = {}
            rest = count - half
            second = other.get(rest)
            if second is None:
                second = self._compose(index, bank, other, mid, rest, False)
            pair = second[0], self.join(a, second[1])
        # Retain all powers and requested lengths, but skip long incidental
        # remainders so a single large count cannot pollute the table.
        if requested or count <= 16 or not count & (count - 1):
            lane[count] = pair
            self.stored += 1
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        bank = self.runs.get(index)
        if bank is None:
            bank = self.runs[index] = {}
        lane = bank.get(state)
        if lane is None:
            lane = bank[state] = {}
        else:
            hit = lane.get(count)
            if hit is not None:
                return hit
        pair = self._compose(index, bank, lane, state, count)
        if self.stored > self.limit:
            self.runs.clear()
            self.stored = 0
        return pair


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
