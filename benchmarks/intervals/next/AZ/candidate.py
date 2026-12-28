"""Ordered interval folds and orbit decomposition for trusted, pure callbacks."""


class _Lap:
    """One anchor per discovered cycle. All entry phases share its powers."""

    __slots__ = "states", "prefix", "powers", "products"

    def __init__(self, states, steps, join):
        self.states = states
        total = steps[states[0]][1]
        self.prefix = []
        for q in states[1:]:
            self.prefix.append(total)
            total = join(total, steps[q][1])
        self.powers = [total]
        self.products = {}

    def product(self, n, join):
        # n > 0. Avoid joining with an identity, even on a cold miss.
        if n == 1:
            return self.powers[0]
        cache = self.products
        if n in cache:
            return cache[n]
        powers = self.powers
        k = n.bit_length() - 1
        while len(powers) <= k:
            powers.append(join(powers[-1], powers[-1]))
        value = powers[k]
        left = n - (1 << k)
        while left:
            k = left.bit_length() - 1
            value = join(value, powers[k])
            left -= 1 << k
        if len(cache) == 16:
            cache.clear()
        cache[n] = value
        return value


class _Orbit:
    """Single-position transitions, with a path to an anchor for each known state."""

    __slots__ = "steps", "routes", "item"

    def __init__(self, item):
        self.steps = {}
        self.routes = {}
        self.item = (item,)

    def discover(self, start, count, index, scan, join):
        steps, routes = self.steps, self.routes
        path, seen = [], {}
        q = start
        while q not in routes and q not in seen:
            if len(path) == count:
                return None
            seen[q] = len(path)
            path.append(q)
            step = steps.get(q)
            if step is None:
                step = steps[q] = scan(self.item, index, q)
            q = step[0]

        if q not in routes:
            lap = _Lap(path[seen[q]:], steps, join)
            # The zero-distance head is never joined.
            routes[q] = (0, None, lap)
        for s in reversed(path):
            if s == q:
                continue
            nxt, value = steps[s]
            distance, head, lap = routes[nxt]
            routes[s] = distance + 1, join(value, head) if distance else value, lap
        return routes[start]


class _Engine:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.base = base
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (self.n + width - 1) // width
        self.height = (self.blocks - 1).bit_length() if self.blocks else 0
        self.leaf = 1 << self.height
        self.hole = object()
        self.clear()

    def clear(self):
        self.fallback = None
        self.tree = None
        self.orbits = {}
        self.recent = {}
        self.edges = {}
        self.sides = {}
        self.room = 4096
        self.requests = 0
        self.edited = None
        self.localized = False
        self.outside = None

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        orbit = self.orbits.get(index)
        if orbit is None:
            if len(self.orbits) == 64:
                self.orbits.clear()
            orbit = self.orbits[index] = _Orbit(self.data[index])
        steps = orbit.steps
        if count == 1:
            pair = steps.get(state)
            if pair is None:
                pair = steps[state] = self.scan(orbit.item, index, state)
            return pair
        join = self.join
        route = orbit.routes.get(state)
        if route is None and count > 4:
            route = orbit.discover(state, count, index, self.scan, join)
        if route is None or count < route[0]:
            # A short walk, or it ends before reaching the chosen anchor.
            pair = steps.get(state)
            if pair is None:
                pair = steps[state] = self.scan(orbit.item, index, state)
            state, total = pair
            for _ in range(count - 1):
                step = steps.get(state)
                if step is None:
                    step = steps[state] = self.scan(orbit.item, index, state)
                state, value = step
                total = join(total, value)
            return state, total

        distance, total, lap = route
        rounds, tail = divmod(count - distance, len(lap.states))
        if rounds:
            body = lap.product(rounds, join)
            total = join(total, body) if distance else body
        if tail:
            end = lap.prefix[tail - 1]
            total = join(total, end) if distance or rounds else end
        return lap.states[tail], total

    def _raw(self, lo, hi):
        return self.scan(tuple(self.data[lo:hi]), lo, 0)

    def _edge(self, key, lo, hi):
        # A partial edge always stops at the next block boundary (or starts
        # at the preceding one). One signed endpoint specifies the entire gap.
        edges = self.edges
        value = edges.get(key, self.hole)
        if value is self.hole:
            if len(edges) == 512:
                edges.clear()
            value = edges[key] = self._raw(lo, hi)[1]
        return value

    def _node(self, j):
        # Flat tree with a clipped final leaf. Cache contributions directly.
        tree = self.tree
        value = tree[j]
        if value is self.hole:
            if j >= self.leaf:
                lo = (j - self.leaf) * self.width
                value = self._raw(lo, lo + self.width)[1]
            else:
                right = 2 * j + 1
                value = self._node(right - 1)
                if (right << (self.height - j.bit_length())) < self.leaf + self.blocks:
                    value = self.join(value, self._node(right))
            tree[j] = value
        return value

    def _fold(self, lo, hi):
        # Take nodes from both ends. Right nodes must be prepended.
        lo += self.leaf
        hi += self.leaf
        a = b = hole = self.hole
        join = self.join
        while lo < hi:
            if lo & 1:
                x = self._node(lo)
                a = x if a is hole else join(a, x)
                lo += 1
            if hi & 1:
                hi -= 1
                x = self._node(hi)
                b = x if b is hole else join(x, b)
            lo >>= 1
            hi >>= 1
        if a is hole:
            return b
        return a if b is hole else join(a, b)

    def _across(self, lo, hi):
        # End blocks first differ at bit k. Their separating midpoint uniquely
        # identifies a dyadic node and hence two disjoint directional tables.
        k = (lo ^ (hi - 1)).bit_length() - 1
        mid = ((hi - 1) >> k) << k
        sides = self.sides.get(mid)
        if sides is None:
            if hi - lo > self.room:
                return self._fold(lo, hi)
            sides = self.sides[mid] = ([], [])
        left, right = sides
        a, b = mid - lo, hi - mid
        if a <= len(left) and b <= len(right):
            return self.join(left[a - 1], right[b - 1])
        need = max(0, a - len(left)) + max(0, b - len(right))
        if need > self.room:
            # Keep existing hot boundaries and use the tree on a capacity miss.
            return self._fold(lo, hi)
        self.room -= need
        join = self.join
        center = self.leaf + mid
        while len(left) < a:
            value = self._node(center - len(left) - 1)
            left.append(join(value, left[-1]) if left else value)
        while len(right) < b:
            value = self._node(center + len(right))
            right.append(join(right[-1], value) if right else value)
        return join(left[a - 1], right[b - 1])

    def _whole(self):
        # While edits stay in one block, fold the untouched prefix and
        # suffix once. The two folds need not be tree nodes themselves.
        if not self.localized:
            return self._node(1)
        i = self.edited
        if self.outside is None:
            before = self._fold(0, i) if i else self.hole
            after = self._fold(i + 1, self.blocks) if i + 1 < self.blocks else self.hole
            self.outside = before, after
        before, after = self.outside
        value = self._node(self.leaf + i)
        if i:
            value = self.join(before, value)
        if i + 1 < self.blocks:
            value = self.join(value, after)
        return value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.states != 1:
            # An unknown incoming state prevents independent right aggregation.
            if self.fallback is None:
                self.fallback = self.base(tuple(self.data), self.scan, self.join,
                                          self.identity, width=self.width, states=self.states)
            return self.fallback.query(lo, hi, state)

        key = lo * (self.n + 1) + hi
        answer = self.recent.get(key)
        if answer is not None:
            return answer

        width = self.width
        whole = lo == 0 and hi == self.n
        if hi - lo < 2 * width:
            answer = self._raw(lo, hi)
        else:
            if self.tree is None:
                self.tree = [self.hole] * (2 * self.leaf)
            if whole:
                answer = 0, self._whole()
            else:
                if self.requests < 4:
                    self.requests += 1
                first = (lo + width - 1) // width
                stop = hi // width
                if self.requests >= 4 and stop - first > 1:
                    total = self._across(first, stop)
                else:
                    total = self._fold(first, stop)
                if lo < first * width:
                    total = self.join(self._edge(lo, lo, first * width), total)
                if stop * width < hi:
                    total = self.join(total, self._edge(~hi, stop * width, hi))
                answer = 0, total
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        tree, hole = self.tree, self.hole
        edited = None
        for index, item in edits:
            if self.data[index] is item:
                continue
            block = index // self.width
            if edited is None:
                edited = block
            elif edited != block:
                edited = -1
            self.data[index] = item
            if self.orbits:
                self.orbits.pop(index, None)
            if tree is not None:
                j = self.leaf + block
                while j and tree[j] is not hole:
                    tree[j] = hole
                    j >>= 1
        if edited is not None:
            self.recent.clear()
            self.edges.clear()
            if self.sides:
                self.sides.clear()
                self.room = 4096
            self.requests = 0
            self.localized = edited >= 0 and edited == self.edited and self.height > 2
            if not self.localized:
                self.outside = None
            self.edited = edited
            if self.fallback is not None:
                self.fallback.replace(edits)


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
