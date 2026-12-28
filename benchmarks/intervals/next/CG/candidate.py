"""Lazy interval reduction and cycle summaries for pure bounded-state scans."""

from collections import OrderedDict


_MAX_PATH = 256  # Bound the length of materialized prefix and suffix products.


class _Orbit:
    """One absolute position. A component owns one set of powers of its cycle."""

    __slots__ = ("piece", "edges", "routes", "weight", "last_count", "last_state", "last")

    def __init__(self, item):
        self.piece = (item,)
        self.edges = {}
        self.routes = {}
        self.weight = self.last_count = 0

    def _trace(self, engine, index, state, count):
        # Learn only the visited part of the functional graph.
        path, seen = [], {}
        edges, routes, join = self.edges, self.routes, engine.join
        q = state
        cold = not edges
        while q not in routes and q not in seen:
            if len(path) == count:
                return None
            if len(path) == _MAX_PATH:
                self.routes = None
                return None
            seen[q] = len(path)
            path.append(q)
            pair = edges.get(q)
            if pair is None:
                edges[q] = pair = engine.scan(self.piece, index, q)
                self.weight += 1
            q = pair[0]

        if q in routes:
            distance, suffix, cuts, powers = routes[q]
            if len(path) + distance > count:
                return None
            if len(path) + distance > _MAX_PATH:
                self.routes = None
                return None
        else:
            # Cuts give the state and aggregate after each proper cycle prefix.
            start = seen[q]
            if cold and count - start < 2 * (len(path) - start):
                # A first request for less than two laps can use the edges
                # already discovered without allocating summaries for all cuts.
                return None
            cuts = [(q, engine.identity)]
            total = edges[q][1]
            for j in range(start + 1, len(path)):
                node = path[j]
                cuts.append((node, total))
                total = join(total, edges[node][1])
            powers = [total]
            self.weight += 63
            distance, suffix = 0, engine.identity
            routes[q] = (distance, suffix, cuts, powers)

        # The suffix at each node goes forward to the same cycle anchor.
        for node in reversed(path):
            if node == q:
                distance, suffix = 0, engine.identity
                continue
            v = edges[node][1]
            suffix = join(v, suffix) if distance else v
            distance += 1
            routes[node] = (distance, suffix, cuts, powers)
        return routes[state]

    def run(self, engine, index, count, state):
        if count == self.last_count and state == self.last_state:
            return self.last

        edges = self.edges
        join = engine.join
        route = self.routes.get(state) if self.routes is not None else None
        if route is None and count > 8:
            if self.routes is not None:
                route = self._trace(engine, index, state, count)
            if self.routes is None:
                return engine._fallback().repeat(index, count, state)

        if route is None or count < route[0]:
            # Short runs and runs ending before the anchor need no powers.
            pair = edges.get(state)
            if pair is None:
                edges[state] = pair = engine.scan(self.piece, index, state)
                self.weight += 1
            if count == 1:
                return pair
            q, total = pair
            for _ in range(count - 1):
                pair = edges.get(q)
                if pair is None:
                    edges[q] = pair = engine.scan(self.piece, index, q)
                    self.weight += 1
                q, value = pair
                total = join(total, value)
        else:
            distance, total, cuts, powers = route
            cycles, tail = divmod(count - distance, len(cuts))
            if cycles:
                bits = cycles.bit_length()
                while len(powers) < bits:
                    powers.append(join(powers[-1], powers[-1]))
                high = bits - 1
                total = join(total, powers[high]) if distance else powers[high]
                cycles -= 1 << high
                while cycles:
                    high = cycles.bit_length() - 1
                    total = join(total, powers[high])
                    cycles -= 1 << high
            q, rest = cuts[tail]
            if tail:
                total = join(total, rest) if count > tail else rest
        self.last_count, self.last_state = count, state
        self.last = q, total
        return self.last


class _Engine:
    __slots__ = ("base", "data", "n", "scan", "join", "identity", "width", "states",
                 "block_width", "blocks", "empty", "layers", "credit", "dirty",
                 "recent", "whole", "multi", "orbits", "used", "budget")

    def __init__(self, base, items, scan, join, identity, width, states):
        self.base, self.data, self.n = base, items, len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.block_width = max(width, (self.n + 8191) // 8192)
        self.blocks = (self.n + self.block_width - 1) // self.block_width
        self.empty = object()
        self.budget = max(16384, 64 * states)
        self.clear()

    def clear(self):
        self.layers = self.multi = self.whole = None
        self.credit = self.used = 0
        self.dirty = set()
        self.recent = {}
        self.orbits = OrderedDict()

    def _fallback(self):
        if self.multi is None:
            # A long path may already have supplied atomic answers. Reuse those
            # at the same absolute offset, even when switching to binary lifting.
            cache, scan = self.orbits, self.scan

            def reuse(piece, offset, state):
                if len(piece) == 1:
                    atom = cache.get(offset)
                    if atom is not None:
                        pair = atom.edges.get(state)
                        if pair is not None:
                            return pair
                return scan(piece, offset, state)

            self.multi = self.base(tuple(self.data), reuse, self.join, self.identity,
                                   width=self.width, states=self.states)
        return self.multi

    def _raw(self, lo, hi):
        data = self.data
        if type(data) is tuple:
            return self.scan(data[lo:hi], lo, 0)
        piece = tuple(data) if lo == 0 and hi == self.n else tuple(data[lo:hi])
        return self.scan(piece, lo, 0)

    def _allocate(self):
        layers = []
        size = self.blocks
        while True:
            layers.append([self.empty] * size)
            if size == 1:
                break
            size = (size + 1) >> 1
        self.layers = layers
        self.dirty.clear()

    def _fill(self, level, i):
        # Only absent slots enter this method. A clipped node may have one child.
        if not level:
            start = i * self.block_width
            value = self._raw(start, start + self.block_width)[1]
        else:
            children = self.layers[level - 1]
            j = i << 1
            value = children[j]
            if value is self.empty:
                value = self._fill(level - 1, j)
            if j + 1 < len(children):
                right = children[j + 1]
                if right is self.empty:
                    right = self._fill(level - 1, j + 1)
                value = self.join(value, right)
        self.layers[level][i] = value
        return value

    def _repair(self, full):
        layers, dirty, missing = self.layers, self.dirty, self.empty
        if not full or layers[-1][0] is missing:
            # In a partial tree a missing child implies missing ancestors.
            for i in dirty:
                for layer in layers:
                    if layer[i] is missing:
                        break
                    layer[i] = missing
                    i >>= 1
            dirty.clear()
            return

        # A materialized root lets us repair edits bottom up. A reused
        # contribution object means the next level needs no change on this path.
        todo, parents = dirty, set()
        w = self.block_width
        for i in todo:
            start = i * w
            value = self._raw(start, start + w)[1]
            if value is not layers[0][i]:
                layers[0][i] = value
                parents.add(i >> 1)
        todo.clear()
        for level in range(1, len(layers)):
            if not parents:
                break
            todo, parents = parents, todo
            children, layer = layers[level - 1], layers[level]
            for i in todo:
                j = i << 1
                value = children[j]
                if j + 1 < len(children):
                    value = self.join(value, children[j + 1])
                if value is not layer[i]:
                    layer[i] = value
                    parents.add(i >> 1)
            todo.clear()
        dirty.clear()

    def _range(self, lo, hi):
        layers, w, missing = self.layers, self.block_width, self.empty
        i = (lo + w - 1) // w
        j = self.blocks if hi == self.n else hi // w
        left = self._raw(lo, i * w)[1] if i * w != lo else missing
        right = self._raw(j * w, hi)[1] if j * w < hi else missing
        level = 0
        while i < j:
            layer = layers[level]
            if i & 1:
                value = layer[i]
                if value is missing:
                    value = self._fill(level, i)
                left = value if left is missing else self.join(left, value)
                i += 1
            if j & 1:
                j -= 1
                value = layer[j]
                if value is missing:
                    value = self._fill(level, j)
                right = value if right is missing else self.join(value, right)
            i >>= 1
            j >>= 1
            level += 1
        if left is missing:
            return right
        return left if right is missing else self.join(left, right)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.states != 1:
            return self._fallback().query(lo, hi, state)

        full = lo == 0 and hi == self.n
        length = hi - lo
        if full:
            if self.whole is not None:
                return self.whole
        else:
            if length < 8:
                return self._raw(lo, hi)
            key = lo * self.n + hi
            cached = self.recent.get(key)
            if cached is not None:
                return cached

        if length < 2 * self.block_width:
            pair = self._raw(lo, hi)
        elif self.layers is None and self.credit * 2 < self.n:
            self.credit += length
            pair = self._raw(lo, hi)
        else:
            if self.layers is None:
                self._allocate()
            elif self.dirty:
                self._repair(full)
            if full:
                value = self.layers[-1][0]
                if value is self.empty:
                    value = self._fill(len(self.layers) - 1, 0)
            else:
                value = self._range(lo, hi)
            pair = 0, value

        if full:
            self.whole = pair
        else:
            if len(self.recent) >= 256:
                self.recent.clear()
            self.recent[key] = pair
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        cache = self.orbits
        atom = cache.get(index)
        if atom is None:
            atom = cache[index] = _Orbit(self.data[index])
        else:
            cache.move_to_end(index)
        old = atom.weight
        pair = atom.run(self, index, count, state)
        if atom.weight != old:
            self.used += atom.weight - old
            while self.used > self.budget:
                self.used -= cache.popitem(last=False)[1].weight
        return pair

    def replace(self, edits):
        if not edits:
            return
        if self.multi is not None:
            self.multi.replace(edits)
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, dirty = self.data, self.dirty
        track = self.layers is not None or self.credit
        changed = False
        for pos, value in edits:
            if data[pos] is value:
                continue
            data[pos] = value
            changed = True
            if self.orbits:
                atom = self.orbits.pop(pos, None)
                if atom is not None:
                    self.used -= atom.weight
            if track:
                dirty.add(pos // self.block_width)
        if changed:
            self.whole = None
            self.recent.clear()
            if len(dirty) * 2 >= self.blocks:
                self.layers = None
                self.credit = 0
                dirty.clear()


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
