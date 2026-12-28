"""Local reuse of interval boundaries, edit spans and repeated state paths."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


def _windows(edits, lo, hi, width):
    # Bound the number of seams. Close edits share one mutable span.
    if len(edits) == 1 or len(edits) > 8 or hi - lo <= width:
        return ((lo, hi),)
    spans = []
    for pos in sorted(i for i, _ in edits):
        if spans and pos - spans[-1][1] <= width // 2:
            spans[-1] = (spans[-1][0], pos + 1)
        else:
            spans.append((pos, pos + 1))
    return tuple(spans)


class _Engine:
    __slots__ = ('data', 'n', 'scan', 'join', 'identity', 'width', 'blocks',
                 'base', 'budget', 'exact', 'parts', 'split', 'sampled',
                 'windows', 'changed', 'hot', 'sides', 'atoms', 'volume', '__weakref__')

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << max(0, self.blocks - 1).bit_length()
        self.budget = max(8192, 8 * states)
        self.clear()

    def clear(self):
        self.exact = {}
        self.parts = {}
        self.split = set()
        self.sampled = False
        self.windows = ()
        self.changed = 0
        self.hot = False
        self.sides = {}
        self.atoms = {}
        self.volume = 0

    def _remember(self, key, result):
        if len(self.exact) >= 1024:
            self.exact.clear()
        self.exact[key] = result
        return result

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _combine(self, left, right):
        return right[0], self.join(left[1], right[1])

    def _part(self, node, lo, span, state):
        # Untouched subtrees are a single scan. Only edits open a path.
        hit = self.parts.get(node)
        if hit is not None and hit[0] == state:
            return hit[1]
        if node not in self.split:
            result = self._raw(lo, lo + span, state)
        else:
            half = span // 2
            result = self._part(node * 2, lo, half, state)
            if lo + half < self.n:
                tail = self._part(node * 2 + 1, lo + half, half, result[0])
                result = self._combine(result, tail)
        self.parts[node] = (state, result)
        return result

    def _range(self, lo, hi, state):
        w = self.width
        if lo == 0 and hi == self.n:
            return self._part(1, 0, self.base * w, state)
        if hi - lo < 4 * w:
            return self._raw(lo, hi, state)

        block = (lo + w - 1) // w
        stop = hi // w
        result = None
        if lo < block * w:
            result = self._raw(lo, block * w, state)
            state = result[0]
        while block < stop:
            level = (stop - block).bit_length() - 1
            if block:
                level = min(level, (block & -block).bit_length() - 1)
            chunk = self._part((self.base + block) >> level,
                               block * w, w << level, state)
            result = chunk if result is None else self._combine(result, chunk)
            state = chunk[0]
            block += 1 << level
        if stop * w < hi:
            result = self._combine(result, self._raw(stop * w, hi, state))
        return result

    def _side(self, lo, hi, state):
        key = lo, hi, state
        result = self.sides.get(key)
        if result is None:
            result = self._range(lo, hi, state)
            if len(self.sides) >= 32:
                self.sides.clear()
            self.sides[key] = result
        return result

    def _patch(self, lo, hi, state):
        # Stable gaps can be reused even when neither end is block aligned.
        result = None
        for start, stop in self.windows:
            if lo < start:
                gap = self._side(lo, start, state)
                result = gap if result is None else self._combine(result, gap)
                state = gap[0]
            change = self._raw(start, stop, state)
            result = change if result is None else self._combine(result, change)
            state = change[0]
            lo = stop
        if lo < hi:
            result = self._combine(result, self._side(lo, hi, state))
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        hit = self.exact.get(key)
        if hit is not None:
            return hit
        if self.hot:
            self.sampled = True
            a, b = self.windows[0][0], self.windows[-1][1]
            if hi <= a or lo >= b:
                return self._remember(key, self._side(lo, hi, state))
            if lo <= a and b <= hi and hi - lo >= 2 * self.changed:
                return self._remember(key, self._patch(lo, hi, state))
        if not self.sampled:
            self.sampled = True
            result = self._raw(lo, hi, state)
        else:
            result = self._range(lo, hi, state)
        return self._remember(key, result)

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            data = self.data = list(data)
        dirty = set()
        a, b = self.n, 0
        for pos, value in edits:
            if data[pos] is value:
                continue
            data[pos] = value
            if self.atoms:
                self.atoms.pop(pos, None)
            dirty.add(pos // self.width)
            if pos < a:
                a = pos
            if pos >= b:
                b = pos + 1
        if not dirty:
            return
        self.exact.clear()
        windows = _windows(edits, a, b, self.width)
        self.hot = self.windows == windows
        if not self.hot:
            self.sides.clear()
            self.windows = windows
            self.changed = sum(stop - start for start, stop in windows)
        if not self.sampled:
            return
        if 3 * len(dirty) >= self.blocks:
            self.parts.clear()
            self.split.clear()
            return

        # Invalidate all affected ancestors, including previously unsplit
        # ones. A missing summary alone does not prove an ancestor is clean.
        touched = set()
        for block in dirty:
            node = self.base + block
            self.parts.pop(node, None)
            node >>= 1
            while node and node not in touched:
                touched.add(node)
                self.parts.pop(node, None)
                node >>= 1
        self.split.update(touched)

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        key = ~index, count, state
        hit = self.exact.get(key)
        if hit is not None:
            return hit
        atom = self.atoms.get(index)
        if atom is None:
            atom = self.atoms[index] = ({}, {})
        steps, paths = atom
        if count == 1:
            answer = steps.get(state)
            if answer is None:
                answer = steps[state] = self.scan((self.data[index],), index, state)
                self.volume += 1
        else:
            path = paths.get(state)
            if path is None:
                path = paths[state] = _Path(state, self.identity)
                self.volume += 1
            before = len(path.prefix) + len(path.powers)
            answer = path.run(self, steps, index, count)
            self.volume += len(path.prefix) + len(path.powers) - before
        if self.volume > self.budget:
            self.atoms.clear()
            self.volume = 0
        return self._remember(key, answer)


class _Path:
    """One incrementally discovered deterministic orbit for a fixed position."""
    __slots__ = ('prefix', 'seen', 'start', 'ring', 'powers', 'last')

    def __init__(self, state, identity):
        self.prefix = [(state, identity)]
        self.seen = {state: 0}
        self.start = 0
        self.ring = None
        self.powers = []
        self.last = None

    def run(self, engine, steps, index, count):
        prefix = self.prefix
        if count < len(prefix):
            return prefix[count]
        combine = engine._combine
        while self.ring is None and len(prefix) <= count:
            state = prefix[-1][0]
            edge = steps.get(state)
            if edge is None:
                edge = steps[state] = engine.scan((engine.data[index],), index, state)
            result = edge if len(prefix) == 1 else combine(prefix[-1], edge)
            prefix.append(result)
            end = result[0]
            first = self.seen.get(end)
            if first is None:
                self.seen[end] = len(prefix) - 1
                continue

            # A prefix contribution cannot be subtracted. Build all partial
            # cycles from the cycle boundary using the saved one-step edges.
            self.seen = None
            self.start = first
            if first == 0:
                ring = prefix
            else:
                ring = [(end, engine.identity)]
                for _ in range(len(prefix) - first - 1):
                    edge = steps[ring[-1][0]]
                    ring.append(edge if len(ring) == 1 else combine(ring[-1], edge))
            self.ring = ring
            self.powers = [ring[-1][1]]
            self.last = (1, result[1])
        if count < len(prefix):
            return prefix[count]

        laps, offset = divmod(count - self.start, len(self.ring) - 1)
        prev = self.last
        if prev is not None and laps == prev[0]:
            total = prev[1]
        else:
            join = engine.join
            powers = self.powers
            while len(powers) < laps.bit_length():
                powers.append(join(powers[-1], powers[-1]))
            bit = laps.bit_length() - 1
            total = powers[bit]
            left = laps ^ (1 << bit)
            while left:
                bit = left.bit_length() - 1
                total = join(total, powers[bit])
                left ^= 1 << bit
            if self.start:
                total = join(prefix[self.start][1], total)
            self.last = laps, total
        end, tail = self.ring[offset]
        if offset:
            total = engine.join(total, tail)
        return end, total
