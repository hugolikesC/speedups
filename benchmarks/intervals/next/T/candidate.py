"""Ordered interval products with local certificates and finite-state orbits."""


def _frontier(leaves, join, masks, first, changed):
    # Bit j is a surviving suffix representative. The highest bit is newest.
    live = masks[first - 1] if first else 0
    last = changed.bit_length() - 1
    for i in range(first, len(leaves)):
        right = leaves[i]
        while live:
            j = live.bit_length() - 1
            left = leaves[j]
            result = join(left, right)
            if result is left:
                break
            if result is not right:
                return False
            live ^= 1 << j
        live |= 1 << i
        # Beyond the last edit, identical positions with unchanged witnesses
        # certify that every subsequent update of this stack is unchanged.
        if i >= last and live == masks[i] and not (live & changed):
            break
        masks[i] = live
    return True


class _Blocks:
    """A stateless index. Every leaf is an exact absolute-offset scan."""
    __slots__ = ("width", "leaves", "join", "masks", "tree", "bottom")

    def __init__(self, view, width, partial):
        self.join = view.join
        self.width = width
        self.leaves = [view._scan(i, i + width, 0)[1]
                       for i in range(0, view.n, width)]
        self.tree = None
        if partial:
            self.masks = [0] * len(self.leaves)
            if _frontier(self.leaves, self.join, self.masks, 0, 0):
                return
        self._tree()

    def _tree(self):
        self.masks = None
        leaves, join = self.leaves, self.join
        size = self.bottom = 1 << (len(leaves) - 1).bit_length()
        t = self.tree = [None] * (2 * size)
        t[size:size + len(leaves)] = leaves
        end = size + len(leaves)
        while size > 1:
            for i in range(size, end - 1, 2):
                t[i >> 1] = join(t[i], t[i + 1])
            if end & 1:
                t[end >> 1] = t[end - 1]
            size >>= 1
            end = (end + 1) >> 1

    def repair(self, view, dirty):
        leaves, width, join = self.leaves, self.width, self.join
        changed = []
        for i in dirty:
            start = i * width
            value = view._scan(start, start + width, 0)[1]
            if leaves[i] is not value:
                leaves[i] = value
                changed.append(i)
        if not changed:
            return
        if self.masks is not None:
            bits = 0
            for i in changed:
                bits |= 1 << i
            if not _frontier(leaves, join, self.masks, min(changed), bits):
                self._tree()
            return

        t, base = self.tree, self.bottom
        if len(changed) == 1:
            i = changed[0]
            k = base + i
            t[k] = leaves[i]
            end = base + len(leaves)
            while k > 1:
                left = k & ~1
                value = t[left] if left + 1 == end else join(t[left], t[left + 1])
                k >>= 1
                if value is t[k]:
                    break
                t[k] = value
                end = (end + 1) >> 1
            return
        for i in changed:
            t[base + i] = leaves[i]
        end = base + len(leaves)
        parents = {(base + i) >> 1 for i in changed}
        while parents:
            following = set()
            for p in parents:
                i = p << 1
                value = t[i] if i + 1 == end else join(t[i], t[i + 1])
                if value is not t[p]:
                    t[p] = value
                    if p > 1:
                        following.add(p >> 1)
            end = (end + 1) >> 1
            parents = following

    def product(self, first, stop):
        if self.masks is not None:
            bits = self.masks[stop - 1] >> first
            return self.leaves[first + (bits & -bits).bit_length() - 1]
        t, join = self.tree, self.join
        if first == 0 and stop == len(self.leaves):
            return t[1]
        i, j = self.bottom + first, self.bottom + stop
        have_left = have_right = False
        while i < j:
            if i & 1:
                left = join(left, t[i]) if have_left else t[i]
                have_left = True
                i += 1
            if j & 1:
                j -= 1
                right = join(t[j], right) if have_right else t[j]
                have_right = True
            i >>= 1
            j >>= 1
        if not have_left:
            return right
        return join(left, right) if have_right else left


class _Cycle:
    """One orientation shared by every state entering the same cycle."""
    __slots__ = ("tails", "powers", "period")

    def __init__(self, pivot, edges, join, unit):
        self.tails = [(pivot, unit)]
        state, total = edges[pivot]
        self.tails.append((state, total))
        while state != pivot:
            state, part = edges[state]
            total = join(total, part)
            self.tails.append((state, total))
        self.powers = [total]
        self.period = 0

    def power(self, count, join):
        powers = self.powers
        if not self.period:
            while len(powers) < count.bit_length():
                prev = powers[-1]
                twice = join(prev, prev)
                if twice is prev:
                    # C^(2p) = C^p. Above p only the remainder matters.
                    self.period = 1 << (len(powers) - 1)
                    break
                powers.append(twice)
        if self.period and count >= self.period:
            count = self.period + count % self.period
        k = count.bit_length() - 1
        result = powers[k]
        count ^= 1 << k
        while count:
            k = count.bit_length() - 1
            result = join(result, powers[k])
            count ^= 1 << k
        return result


def _discover(engine, index, state, count, edges, paths):
    # Walk at most the requested number of transitions. Stop at any known
    # route or repeated state. Reversing insertion order prepends the edges.
    trail = {}
    s = state
    while s not in paths and s not in trail and len(trail) < count:
        trail[s] = None
        edge = edges.get(s)
        if edge is None:
            edge = edges[s] = engine.scan((engine.data[index],), index, s)
        s = edge[0]
    if s in trail:
        cycle = _Cycle(s, edges, engine.join, engine.unit)
        paths[s] = (0, engine.unit, cycle)
    if s in paths:
        distance, total, cycle = paths[s]
        for q in reversed(trail):
            if q == s:
                distance, total = 0, engine.unit
            else:
                step = edges[q][1]
                total = engine.join(step, total) if distance else step
                distance += 1
                paths[q] = (distance, total, cycle)


class _View:
    __slots__ = ("data", "n", "scan", "join", "unit", "width", "single",
                 "limit", "index", "dirty", "volume", "recent", "graphs", "vertices")

    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.unit = scan, join, identity
        self.width, self.single = width, states == 1
        self.limit = max(8192, 2 * states)
        self.clear()

    def clear(self):
        self.index = None
        self.dirty = set()
        self.volume = self.vertices = 0
        self.recent = {}
        self.graphs = {}

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            data = self.data = list(data)
        changed = False
        for i, value in edits:
            if data[i] is value:
                continue
            changed = True
            data[i] = value
            if self.index is not None:
                self.dirty.add(i // self.index.width)
            if self.graphs:
                old = self.graphs.pop(i, None)
                if old is not None:
                    self.vertices -= len(old[0])
        if changed:
            self.recent.clear()

    def _scan(self, lo, hi, state):
        part = self.data[lo:hi]
        return self.scan(part if type(part) is tuple else tuple(part), lo, state)

    def _range(self, lo, hi):
        n = self.n
        idx = self.index
        if idx is None:
            whole = hi - lo == n
            width = self.width if whole else max(1, self.width // 4, (n + 4095) // 4096)
            if hi - lo < 2 * width:
                return self._scan(lo, hi, 0)
            if not whole:
                self.volume += hi - lo
                if self.volume < 2 * n:
                    return self._scan(lo, hi, 0)
            idx = self.index = _Blocks(self, width, not whole)
        w = idx.width
        first = (lo + w - 1) // w
        stop = hi // w if hi != n else len(idx.leaves)
        if first >= stop:
            return self._scan(lo, hi, 0)
        if self.dirty:
            idx.repair(self, self.dirty)
            self.dirty.clear()
        value = idx.product(first, stop)
        if lo < first * w:
            value = self.join(self._scan(lo, first * w, 0)[1], value)
        if hi != n and stop * w < hi:
            value = self.join(value, self._scan(stop * w, hi, 0)[1])
        return 0, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.unit
        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is None:
            answer = self._range(lo, hi) if self.single else self._stateful(lo, hi, state)
            if len(self.recent) >= 512:
                self.recent.clear()
            self.recent[key] = answer
        return answer

    def _stateful(self, lo, hi, state):
        # State is part of each fragment key. Two paths sharing a boundary
        # state can use the same subsequent fragment even if they began apart.
        w = max(self.width, (self.n + 127) // 128)
        if hi - lo < 2 * w:
            return self._scan(lo, hi, state)
        if self.volume < 2 * self.n:
            self.volume += hi - lo
            if self.volume < 2 * self.n:
                return self._scan(lo, hi, state)
        i = (lo // w + 1) * w
        state, total = self.query(lo, i, state)
        while i < hi:
            stop = min(i + w, hi)
            state, value = self.query(i, stop, state)
            total = self.join(total, value)
            i = stop
        return state, total

    def _walk(self, index, count, state):
        graph = self.graphs.get(index)
        if graph is None:
            graph = self.graphs[index] = ({}, {})
        edges, paths = graph
        if count == 1:
            result = edges.get(state)
            if result is None:
                result = edges[state] = self.scan((self.data[index],), index, state)
                self.vertices += 1
            return result
        route = paths.get(state)
        if route is None:
            before = len(edges)
            _discover(self, index, state, count, edges, paths)
            self.vertices += len(edges) - before
            route = paths.get(state)
        if route is None or count < route[0]:
            s, total = edges[state]
            for _ in range(1, count):
                s, part = edges[s]
                total = self.join(total, part)
            return s, total

        distance, total, cycle = route
        laps, tail = divmod(count - distance, len(cycle.tails) - 1)
        if laps:
            whole = cycle.power(laps, self.join)
            total = self.join(total, whole) if distance else whole
        s, partial = cycle.tails[tail]
        if tail:
            total = self.join(total, partial) if distance or laps else partial
        return s, total

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.unit
        key = ~index, count, state
        answer = self.recent.get(key)
        if answer is None:
            answer = self._walk(index, count, state)
            if self.vertices > self.limit:
                self.graphs.clear()
                self.vertices = 0
            if len(self.recent) >= 512:
                self.recent.clear()
            self.recent[key] = answer
        return answer


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)
