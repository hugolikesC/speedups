"""Reuse ordered products by position and by deterministic state orbits."""


def _row(values, bit, join):
    """Suffixes to each midpoint, then prefixes from that midpoint."""
    row = values.copy()
    half = 1 << bit
    for mid in range(half, len(row), 2 * half):
        for j in range(mid - 2, mid - half - 1, -1):
            row[j] = join(values[j], row[j + 1])
        for j in range(mid + 1, min(len(row), mid + half)):
            row[j] = join(row[j - 1], values[j])
    return row


class _Cycle:
    """A nonempty word between successive visits to the same state."""

    __slots__ = ("states", "values", "join", "prefix", "suffix", "powers", "multiples")

    def __init__(self, states, edges, join, unit):
        self.states = states
        self.values = vals = [edges[s][1] for s in states]
        self.join = join
        self.prefix = front = [unit, vals[0]]
        for x in vals[1:]:
            front.append(join(front[-1], x))
        self.suffix = [vals[-1]]
        self.powers = [front[-1]]
        self.multiples = {}

    def _turns(self, n):
        # Reuse the same full rotations even for different entry phases.
        if n == 1:
            return self.powers[0]
        cache = self.multiples
        if n in cache:
            return cache[n]
        powers, op = self.powers, self.join
        high = n.bit_length() - 1
        while len(powers) <= high:
            powers.append(op(powers[-1], powers[-1]))
        result = powers[high]
        rest = n ^ (1 << high)
        while rest:
            b = rest.bit_length() - 1
            result = op(result, powers[b])
            rest ^= 1 << b
        if len(cache) >= 64:
            cache.clear()
        cache[n] = result
        return result

    def read(self, i, n):
        turns, end = divmod(i + n, len(self.states))
        if not i and not turns:
            value = self.prefix[end]
        elif not turns:
            value = self.values[i]
            for j in range(i + 1, end):
                value = self.join(value, self.values[j])
        else:
            if i:
                # Pay for a suffix only when a different phase needs it.
                length = len(self.states) - i
                back = self.suffix
                while len(back) < length:
                    back.append(self.join(self.values[-len(back) - 1], back[-1]))
                value = back[length - 1]
                if turns > 1:
                    value = self.join(value, self._turns(turns - 1))
            else:
                value = self._turns(turns)
            if end:
                value = self.join(value, self.prefix[end])
        return self.states[end], value


class _Atom:
    """Discover only the states reached by repeats of one absolute index."""

    __slots__ = ("steps", "routes", "recent")

    def __init__(self):
        self.steps = {}
        self.routes = {}
        self.recent = {}

    def run(self, engine, index, start, count):
        edges, routes = self.steps, self.routes
        state = start
        if state not in routes:
            seen = {}
            while state not in routes and state not in seen and len(seen) < count:
                seen[state] = len(seen)
                step = edges.get(state)
                if step is None:
                    step = edges[state] = engine._raw(index, index + 1, state)
                state = step[0]
            if state in seen:
                path = tuple(seen)
                cut = seen[state]
                ring = _Cycle(path[cut:], edges, engine.join, engine.unit)
                for i, s in enumerate(ring.states):
                    routes[s] = 0, engine.unit, ring, i
                path = path[:cut]
            elif state in routes:
                path = tuple(seen)
            else:
                path = ()
            # A route is the transient length and its ordered product, followed
            # by a reference to the unique cycle and its initial phase.
            for s in reversed(path):
                next_state, value = edges[s]
                d, tail, ring, i = routes[next_state]
                if d:
                    value = engine.join(value, tail)
                routes[s] = d + 1, value, ring, i

        route = routes.get(start)
        if route is not None and count >= route[0]:
            d, head, ring, i = route
            if count == d:
                return ring.states[i], head
            if not d:
                return ring.read(i, count)
            end, value = ring.read(i, count - d)
            return end, engine.join(head, value)

        # A short request can end strictly before a known or unknown cycle.
        state, value = edges[start]
        for _ in range(1, count):
            state, part = edges[state]
            value = engine.join(value, part)
        return state, value


class _Engine:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.data, self.scan, self.join, self.unit = items, scan, join, identity
        self.n = len(items)
        self.base, self.states = base, states
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.tile = max(8, self.n.bit_length(), width // 4)
        self.clear()

    def clear(self):
        self.atoms = {}
        self.fallback = None
        self.whole = self.levels = None
        self.dirty = set()
        self.prime = False
        self.recent = {}
        self.rows = None
        self.demand = {}
        self.spent = 0

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _leaves(self, width):
        return [self._raw(i, i + width, 0)[1] for i in range(0, self.n, width)]

    def _root(self):
        levels, op, w = self.levels, self.join, self.width
        if levels is None:
            current = self._leaves(w)
            self.levels = levels = [current]
            while len(current) > 1:
                parents = [op(current[i], current[i + 1])
                           for i in range(0, len(current) - 1, 2)]
                if len(current) & 1:
                    parents.append(current[-1])
                levels.append(parents)
                current = parents
        else:
            changed = set()
            current = levels[0]
            for i in self.dirty:
                value = self._raw(i * w, (i + 1) * w, 0)[1]
                if value is not current[i]:
                    current[i] = value
                    changed.add(i >> 1)
            for parents in levels[1:]:
                if not changed:
                    break
                higher = set()
                for i in changed:
                    j = 2 * i
                    value = current[j]
                    if j + 1 < len(current):
                        value = op(value, current[j + 1])
                    if value is not parents[i]:
                        parents[i] = value
                        higher.add(i >> 1)
                current, changed = parents, higher
        self.dirty.clear()
        return 0, levels[-1][0]

    def _dynamic(self, a, b):
        if self.levels is None or self.dirty:
            self.whole = self._root()
            self.prime = True
        first = a
        while a <= b:
            bit = (b - a + 1).bit_length() - 1
            if a:
                bit = min(bit, (a & -a).bit_length() - 1)
            part = self.levels[bit][a >> bit]
            value = part if a == first else self.join(value, part)
            a += 1 << bit
        return value

    def _range(self, lo, hi):
        mutable = type(self.data) is list
        w = self.width if mutable else self.tile
        a, b = (lo + w - 1) // w, hi // w - 1
        if mutable:
            if a > b:
                return self._raw(lo, hi, 0)
            self.spent = min(self.n + 1, self.spent + (b - a + 1) * w)
            if self.levels is None and self.spent <= self.n:
                return self._raw(lo, hi, 0)
            value = self._dynamic(a, b)
        else:
            # A new level must earn its own construction work. Interleaved
            # requests at unrelated scales cannot activate every level.
            bit = (a ^ b).bit_length() - 1 if a != b else 0
            row = None if self.rows is None else self.rows.get(bit)
            if row is None:
                visits = self.demand.get(bit, 0) + b - a + 1
                if visits <= self.n // w:
                    self.demand[bit] = visits
                    return self._raw(lo, hi, 0)
                if self.rows is None:
                    self.rows = {0: self._leaves(w)}
                    self.spent = self.n + 1
                row = self.rows[0]
                if bit:
                    row = self.rows[bit] = _row(row, bit, self.join)
            value = row[a] if a == b else self.join(row[a], row[b])
        start = a * w
        if lo < start:
            value = self.join(self._raw(lo, start, 0)[1], value)
        end = (b + 1) * w
        if end < hi:
            value = self.join(value, self._raw(end, hi, 0)[1])
        return 0, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.unit
        if self.states > 1:
            # An incoming state can change every block product. Allocate
            # the original stateful evaluator only if such a range is asked.
            if self.fallback is None:
                self.fallback = self.base(tuple(self.data), self.scan, self.join,
                                          self.unit, width=self.width, states=self.states)
            return self.fallback.query(lo, hi, state)
        if lo == 0 and hi == self.n:
            if self.whole is None:
                if self.prime:
                    self.whole = self._root()
                else:
                    self.whole = self._raw(lo, hi, state)
                    self.prime = self.blocks > 1
            return self.whole

        key = lo, hi, state
        got = self.recent.get(key)
        if got is not None:
            return got
        if hi - lo >= 2 * self.tile:
            got = self._range(lo, hi)
        else:
            got = self._raw(lo, hi, state)
        if len(self.recent) == 512:
            self.recent.clear()
        self.recent[key] = got
        return got

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) == 128:
                if count == 1:
                    return self._raw(index, index + 1, state)
                self.atoms.pop(next(iter(self.atoms)))
            atom = self.atoms[index] = _Atom()
        if count == 1:
            step = atom.steps.get(state)
            if step is None:
                step = atom.steps[state] = self._raw(index, index + 1, state)
            return step
        key = state, count
        result = atom.recent.get(key)
        if result is None:
            result = atom.run(self, index, state, count)
            if len(atom.recent) == 256:
                atom.recent.clear()
            atom.recent[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        if self.fallback is not None:
            self.fallback.replace(edits)
        if type(self.data) is tuple:
            self.data = list(self.data)
        changed = False
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            self.data[pos] = item
            changed = True
            if self.atoms:
                self.atoms.pop(pos, None)
            if self.prime or self.spent:
                self.dirty.add(pos // self.width)
        if changed:
            self.whole = None
            self.recent.clear()
            self.rows = None
            self.demand.clear()
            if len(self.dirty) * 2 >= self.blocks:
                self.spent = 0
                self.levels = None
                self.prime = False
                self.dirty.clear()


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
