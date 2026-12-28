"""Ordered interval reductions and two-ended summaries of repeated actions."""


class _Cycle:
    """One canonical rotation. Prefixes, suffixes and powers keep their order."""

    def __init__(self, states, edges, closed, join, identity):
        self.states = states
        prefix = [identity, edges[states[0]][1]]
        for s in states[1:]:
            prefix.append(join(prefix[-1], edges[s][1]))
        self.prefix = prefix
        self.powers = [prefix[-1]]
        self.products = {}

        # A closed record gets us to the start of this canonical rotation.
        closed[states[0]] = 0, identity, self
        suffix = identity
        for d, s in enumerate(reversed(states[1:]), 1):
            x = edges[s][1]
            suffix = x if d == 1 else join(x, suffix)
            closed[s] = d, suffix, self

    def _product(self, q, join):
        products = self.products
        if q in products:
            return products[q]
        # Nearby lengths can share a large aligned quotient even when
        # the exact counts differ. Both pieces use the same rotation.
        low = q & 255
        if low and q > 255:
            whole = join(self._product(q - low, join), self._product(low, join))
        else:
            powers = self.powers
            level = q.bit_length() - 1
            while len(powers) <= level:
                powers.append(join(powers[-1], powers[-1]))
            whole = powers[level]
            rest = q - (1 << level)
            while rest:
                level = rest.bit_length() - 1
                whole = join(whole, powers[level])
                rest -= 1 << level
        if len(products) == 128:
            products.clear()
        products[q] = whole
        return whole

    def finish(self, count, distance, left, join):
        q, j = divmod(count - distance, len(self.states))
        if q:
            whole = self._product(q, join)
            left = join(left, whole) if distance else whole
        if j:
            right = self.prefix[j]
            left = join(left, right) if distance or q else right
        return self.states[j], left


class _Orbit:
    """Discovered successors for one absolute offset only."""

    def __init__(self, index, item):
        self.index = index
        self.piece = (item,)
        self.edges = {}
        self.closed = {}
        self.recent = {}

    def run(self, state, count, scan, join, identity):
        edges = self.edges
        if count == 1:
            ans = edges.get(state)
            if ans is None:
                ans = edges[state] = scan(self.piece, self.index, state)
            return ans
        key = state, count
        reply = self.recent.get(key)
        if reply is not None:
            return reply

        closed = self.closed
        start = state
        if state not in closed:
            path = {}
            while state not in closed and state not in path and len(path) < count:
                path[state] = len(path)
                edge = edges.get(state)
                if edge is None:
                    edge = edges[state] = scan(self.piece, self.index, state)
                state = edge[0]
            if state in path:
                order = tuple(path)
                cut = path[state]
                _Cycle(order[cut:], edges, closed, join, identity)
                path = order[:cut]
            if state in closed:
                d, suffix, cycle = closed[state]
                for s in reversed(path):
                    x = edges[s][1]
                    suffix = join(x, suffix) if d else x
                    d += 1
                    closed[s] = d, suffix, cycle

        record = closed.get(start)
        if record is not None and count >= record[0]:
            distance, left, cycle = record
            reply = cycle.finish(count, distance, left, join)
        else:
            # The request ends before the first shared boundary.
            state, value = edges[start]
            for _ in range(count - 1):
                state, x = edges[state]
                value = join(value, x)
            reply = state, value
        if len(self.recent) == 512:
            self.recent.clear()
        self.recent[key] = reply
        return reply


class _View:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.base = base
        self.items = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.n = len(items)
        self.blocks = (self.n + width - 1) // width
        self.clear()

    def clear(self):
        self.orbits = {}
        self.forward = None
        self.recent = {}
        self.leaves = {}
        self.cuts = {}
        self.levels = None
        self.full = None
        self.dirty = set()

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        orbit = self.orbits.get(index)
        if orbit is None:
            orbit = self.orbits[index] = _Orbit(index, self.items[index])
        return orbit.run(state, count, self.scan, self.join, self.identity)

    def _local(self, lo, hi):
        key = lo, hi
        pair = self.recent.get(key)
        if pair is None:
            pair = self.scan(tuple(self.items[lo:hi]), lo, 0)
            if len(self.recent) == 4096:
                self.recent.clear()
            self.recent[key] = pair
        return pair

    def _leaf(self, block):
        pair = self.leaves.get(block)
        if pair is None:
            start = block * self.width
            pair = self.scan(tuple(self.items[start:start + self.width]), start, 0)
            self.leaves[block] = pair
        return pair[1]

    def _middle(self, a, b):
        # The highest differing bit selects a unique dyadic cut. Both
        # sides grow outwards only as far as a request has required.
        if b == a + 1:
            return self._leaf(a)
        bit = (a ^ (b - 1)).bit_length() - 1
        mid = ((a >> bit) | 1) << bit
        sides = self.cuts.get(mid)
        if sides is None:
            sides = self.cuts[mid] = ([self._leaf(mid - 1)], [self._leaf(mid)])
        left, right = sides
        join = self.join
        while len(left) < mid - a:
            left.append(join(self._leaf(mid - len(left) - 1), left[-1]))
        while len(right) < b - mid:
            right.append(join(right[-1], self._leaf(mid + len(right))))
        return join(left[mid - a - 1], right[b - mid - 1])

    def _root(self):
        # Repeated queries touching both array boundaries can share a
        # balanced reduction. Only propagate changed child references.
        levels = self.levels
        join = self.join
        if levels is None:
            row = [self._leaf(i) for i in range(self.blocks)]
            levels = [row]
            while len(row) > 1:
                above = [join(row[i], row[i + 1]) for i in range(0, len(row) - 1, 2)]
                if len(row) & 1:
                    above.append(row[-1])
                levels.append(above)
                row = above
            self.levels = levels
        else:
            row = levels[0]
            parents = set()
            for i in self.dirty:
                val = self._leaf(i)
                if row[i] is not val:
                    row[i] = val
                    parents.add(i >> 1)
            for above in levels[1:]:
                if not parents:
                    break
                again = set()
                for i in parents:
                    p = i * 2
                    val = join(row[p], row[p + 1]) if p + 1 < len(row) else row[p]
                    if val is not above[i]:
                        above[i] = val
                        again.add(i >> 1)
                parents = again
                row = above
        return 0, levels[-1][0]

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.states > 1:
            # A right-hand range needs the incoming state of its left neighbor.
            if self.forward is None:
                self.forward = self.base(tuple(self.items), self.scan, self.join,
                                         self.identity, width=self.width, states=self.states)
            return self.forward.query(lo, hi, state)
        width = self.width
        if not lo and hi == self.n:
            if self.full is None:
                if hi <= 2 * width or len(self.dirty) * 2 >= self.blocks:
                    self.full = self.scan(tuple(self.items), 0, 0)
                    self.levels = None
                else:
                    self.full = self._root()
                self.dirty.clear()
            return self.full
        if hi - lo <= 2 * width:
            return self._local(lo, hi)
        key = lo, hi
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        first = (lo + width - 1) // width
        stop = self.blocks if hi == self.n else hi // width
        value = self._middle(first, stop)
        if lo < first * width:
            value = self.join(self._local(lo, first * width)[1], value)
        if stop * width < hi:
            value = self.join(value, self._local(stop * width, hi)[1])
        if len(self.recent) == 4096:
            self.recent.clear()
        pair = 0, value
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        items, orbits = self.items, self.orbits
        changed = set()
        for i, item in edits:
            if items[i] is item:
                continue
            items[i] = item
            changed.add(i // self.width)
            if orbits:
                orbits.pop(i, None)
        if not changed:
            return
        if self.forward is not None:
            self.forward.replace(edits)
        self.full = None
        self.recent.clear()
        self.dirty.update(changed)
        for block in changed:
            self.leaves.pop(block, None)
        if not self.cuts:
            return
        if len(changed) * 2 >= self.blocks:
            self.cuts.clear()
            return
        for block in changed:
            half = 1
            while half < self.blocks:
                mid = (block | half) & -half
                sides = self.cuts.get(mid)
                if sides is not None:
                    left, right = sides
                    if block < mid:
                        del left[mid - block - 1:]
                    else:
                        del right[block - mid:]
                    if not left or not right:
                        del self.cuts[mid]
                half <<= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(base, items, scan, join, identity, width, states)
