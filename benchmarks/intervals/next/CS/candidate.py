"""Reuse interval cuts, fixed context around edits and cycles of a single step."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Cuts:
    """Grow disjoint suffixes and prefixes outwards from a shared split."""

    def __init__(self, n, width):
        self.width = width
        self.leaves = [None] * ((n + width - 1) // width)
        self.arms = {}
        self.starts, self.ends = {}, {}

    def _leaf(self, i, raw):
        pair = self.leaves[i]
        if pair is None:
            lo = i * self.width
            pair = self.leaves[i] = raw(lo, lo + self.width, 0)
        return pair[1]

    @staticmethod
    def _edge(cache, key, lo, hi, raw):
        pair = cache.get(key)
        if pair is None:
            if len(cache) >= 512:
                cache.clear()
            pair = cache[key] = raw(lo, hi, 0)
        return pair[1]

    def read(self, lo, hi, n, raw, join):
        w = self.width
        first = (lo + w - 1) // w
        last = (len(self.leaves) if hi == n else hi // w) - 1
        if first == last:
            value = self._leaf(first, raw)
        else:
            bit = (first ^ last).bit_length() - 1
            mid = (last >> bit) << bit
            arms = self.arms.get(mid)
            if arms is None:
                arms = self.arms[mid] = ([], [])
            left, right = arms
            a, b = mid - first, last - mid + 1
            while len(left) < a:
                x = self._leaf(mid - len(left) - 1, raw)
                left.append(join(x, left[-1]) if left else x)
            while len(right) < b:
                x = self._leaf(mid + len(right), raw)
                right.append(join(right[-1], x) if right else x)
            value = join(left[a - 1], right[b - 1])
        if first * w > lo:
            value = join(self._edge(self.starts, lo, lo, first * w, raw), value)
        if (last + 1) * w < hi:
            value = join(value, self._edge(self.ends, hi, (last + 1) * w, hi, raw))
        return 0, value


class _Cycle:
    """The states and ordered products around one canonical cycle boundary."""

    def __init__(self, ring, steps, join, identity):
        self.ring = ring
        self.prefix = [identity, steps[ring[0]][1]]
        for q in ring[1:]:
            self.prefix.append(join(self.prefix[-1], steps[q][1]))
        self.powers = [self.prefix[-1]]
        self.laps = {}

    def read(self, count, join):
        laps, tail = divmod(count, len(self.ring))
        if not laps:
            return self.ring[tail], self.prefix[tail]
        if laps in self.laps:
            value = self.laps[laps]
        else:
            powers = self.powers
            top = laps.bit_length() - 1
            while len(powers) <= top:
                powers.append(join(powers[-1], powers[-1]))
            value = powers[top]
            bits = laps ^ (1 << top)
            while bits:
                top = bits.bit_length() - 1
                value = join(value, powers[top])
                bits ^= 1 << top
            if len(self.laps) >= 32:
                self.laps.clear()
            self.laps[laps] = value
        if tail:
            value = join(value, self.prefix[tail])
        return self.ring[tail], value


class _Orbit:
    """Cache a step per reached state and a path from it to a cycle boundary."""

    def __init__(self, index, item):
        self.index, self.piece = index, (item,)
        self.steps = {}
        self.paths = {}

    def _step(self, q, scan):
        pair = self.steps.get(q)
        if pair is None:
            pair = self.steps[q] = scan(self.piece, self.index, q)
        return pair

    def _link(self, path, route, join):
        distance, suffix, cycle = route
        for q in reversed(path):
            value = self.steps[q][1]
            suffix = join(value, suffix) if distance else value
            distance += 1
            self.paths[q] = distance, suffix, cycle

    def read(self, state, count, scan, join, identity):
        if count == 1:
            return self._step(state, scan)
        paths = self.paths
        if count > 4 and state not in paths:
            q = state
            trail, positions = [], {}
            while len(trail) < count and q not in paths and q not in positions:
                positions[q] = len(trail)
                trail.append(q)
                q = self._step(q, scan)[0]
            if q in positions:
                i = positions[q]
                ring = trail[i:]
                cycle = _Cycle(ring, self.steps, join, identity)
                paths[q] = 0, identity, cycle
                self._link(ring[1:], paths[q], join)
                self._link(trail[:i], paths[q], join)
            elif q in paths:
                self._link(trail, paths[q], join)

        route = paths.get(state)
        if route is not None and count >= route[0]:
            distance, head, cycle = route
            if not distance:
                return cycle.read(count, join)
            if count == distance:
                return cycle.ring[0], head
            end, body = cycle.read(count - distance, join)
            return end, join(head, body)

        # The request ends before the anchor or before a cycle was reached.
        end, value = self._step(state, scan)
        for _ in range(1, count):
            end, x = self._step(end, scan)
            value = join(value, x)
        return end, value


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.single = states == 1
        self.width = width
        self.unit = max(8, self.n.bit_length(), width // 4)
        self.step_limit = max(2048, 2 * states)
        self.clear()

    def clear(self):
        self.cache = {}
        self.orbits = {}
        self.steps = 0
        self.last = self.reply = self.window = self.levels = None
        self.dirty = set()
        self.cuts = None
        self.volume = 0

    def _remember(self, key, result):
        if len(self.cache) >= 1024:
            self.cache.clear()
        self.cache[key] = result
        return result

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = ~index, count, state
        pair = self.cache.get(key)
        if pair is not None:
            return pair
        if self.steps >= self.step_limit:
            self.orbits.clear()
            self.steps = 0
        orbit = self.orbits.get(index)
        if orbit is None:
            orbit = self.orbits[index] = _Orbit(index, self.data[index])
        before = len(orbit.steps)
        result = orbit.read(state, count, self.scan, self.join, self.identity)
        self.steps += len(orbit.steps) - before
        return self._remember(key, result)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        touched = False
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            touched = True
            if self.last is not None and self.last[0] <= i < self.last[1]:
                self.dirty.add(i)
            if self.orbits:
                orbit = self.orbits.pop(i, None)
                if orbit is not None:
                    self.steps -= len(orbit.steps)
        if touched:
            self.cache.clear()
            self.cuts = None
            self.volume = 0

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        if key == self.last:
            if not self.dirty:
                return self.reply
            pair = self._repair(lo, hi, state)
        else:
            self.window = self.levels = None
            pair = self.cache.get(key)
            if pair is not None:
                self.dirty.clear()
                self.last, self.reply = key, pair
                return pair
            if hi - lo > 2 * self.unit:
                if self.volume <= self.n:
                    self.volume += hi - lo
                if self.volume > self.n and self.single:
                    if self.cuts is None:
                        self.cuts = _Cuts(self.n, self.unit)
                    pair = self.cuts.read(lo, hi, self.n, self._raw, self.join)
                elif self.volume > self.n and hi - lo > 2 * self.width:
                    pair = self._interior(lo, hi, state)
            if pair is None:
                pair = self._raw(lo, hi, state)
        self.dirty.clear()
        self.last, self.reply = key, pair
        return self._remember(key, pair)

    def _interior(self, lo, hi, state):
        # Nearby stateful queries can share a middle at matching entry state.
        w = self.width
        a, b = (lo // w + 1) * w, ((hi - 1) // w) * w
        q, left = self._raw(lo, a, state)
        key = a, b, q
        middle = self.cache.get(key)
        if middle is None:
            middle = self._remember(key, self._raw(a, b, q))
        end, right = self._raw(b, hi, middle[0])
        return end, self.join(self.join(left, middle[1]), right)

    def _repair(self, lo, hi, state):
        # Retain a narrow changing window and both immutable contexts.
        length = hi - lo
        if length <= 2 * self.unit or 2 * len(self.dirty) >= length:
            self.window = self.levels = None
            return self._raw(lo, hi, state)
        a, b = min(self.dirty), max(self.dirty) + 1
        window = self.window
        if self.levels is None:
            if window is None or a < window[0] or b > window[1]:
                pad = min(self.unit // 2, length // 32)
                first, stop = max(lo, a - pad), min(hi, b + pad)
                if window is not None:
                    if a >= window[0]:
                        first = window[0]
                    if b <= window[1]:
                        stop = window[1]
                if 3 * (stop - first) <= length:
                    if window is not None and first == window[0]:
                        left = window[2]
                    else:
                        left = self._raw(lo, first, state) if lo < first else (state, self.identity)
                    tail = window[3:] if window is not None and stop == window[1] else [None, None]
                    window = self.window = [first, stop, left, *tail]
                else:
                    window = self.window = None
        if window is not None:
            a, b, (q, context), exit_state, right = window
            end, value = self._raw(a, b, q)
            if lo < a:
                value = self.join(context, value)
            if b < hi:
                if end != exit_state:
                    right = self._raw(b, hi, end)
                    window[3], window[4] = end, right
                return right[0], self.join(value, right[1])
            return end, value

        if self.single:
            w = self.width
            blocks = (length + w - 1) // w
            dirty = {(i - lo) // w for i in self.dirty}
            if 2 * len(dirty) < blocks:
                return self._patch(lo, hi, w, dirty)
        self.levels = None
        return self._raw(lo, hi, state)

    def _patch(self, lo, hi, w, dirty):
        # Dispersed edits on a recurring stateless span. Store only flat
        # arrays of contributions and update each affected parent once.
        join = self.join
        levels = self.levels
        if levels is None:
            layer = [self._raw(i, min(i + w, hi), 0)[1] for i in range(lo, hi, w)]
            levels = self.levels = [layer]
            while len(layer) > 1:
                parent = [join(layer[i], layer[i + 1]) for i in range(0, len(layer) - 1, 2)]
                if len(layer) & 1:
                    parent.append(layer[-1])
                levels.append(parent)
                layer = parent
        else:
            layer = levels[0]
            for i in dirty:
                start = lo + i * w
                layer[i] = self._raw(start, min(start + w, hi), 0)[1]
            for parent in levels[1:]:
                dirty = {i >> 1 for i in dirty}
                for i in dirty:
                    j = 2 * i
                    parent[i] = join(layer[j], layer[j + 1]) if j + 1 < len(layer) else layer[j]
                layer = parent
        return 0, layer[0]
