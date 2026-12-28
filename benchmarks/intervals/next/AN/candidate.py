"""Ordered interval folds and shared cycle products for repeated positions."""


def _digit(table, n, join):
    # n has set bits in just one four-bit window. All unit powers are ready.
    if n not in table:
        bit = n & -n
        table[n] = join(table[bit], _digit(table, n ^ bit, join))
    return table[n]


class _Cycle:
    __slots__ = ("prefix", "powers", "top", "recent")

    def __init__(self, prefix, product):
        self.prefix = prefix
        self.powers = {1: product}
        self.top = 1
        self.recent = {}

    def product(self, n, join):
        # The same anchored lap is used by every entry state in this basin.
        if n in self.recent:
            return self.recent[n]
        powers = self.powers
        top = self.top
        while top * 2 <= n:
            v = powers[top]
            top *= 2
            powers[top] = join(v, v)
        self.top = top
        if n in powers:
            return powers[n]

        shift = (n.bit_length() - 1) & ~3
        part = (n >> shift) << shift
        value = _digit(powers, part, join)
        left = n ^ part
        while left:
            shift = (left.bit_length() - 1) & ~3
            part = (left >> shift) << shift
            value = join(value, _digit(powers, part, join))
            left ^= part
        if len(self.recent) == 64:
            self.recent.clear()
        self.recent[n] = value
        return value


class _Runs:
    __slots__ = ("piece", "offset", "scan", "join", "identity", "states",
                 "levels", "route", "recent")

    def __init__(self, owner, index):
        self.piece = (owner.data[index],)
        self.offset = index
        self.scan, self.join = owner.scan, owner.join
        self.identity, self.states = owner.identity, owner.states
        self.levels = [{}]
        self.route = {}
        self.recent = {}

    def _jump(self, level, state):
        slot = self.levels[level]
        pair = slot.get(state)
        if pair is None:
            if level:
                mid, a = self._jump(level - 1, state)
                end, b = self._jump(level - 1, mid)
                pair = end, self.join(a, b)
            else:
                pair = self.scan(self.piece, self.offset, state)
            slot[state] = pair
        return pair

    def _discover(self, state):
        chain, positions = [], {}
        routes = self.route
        while state not in routes and state not in positions:
            positions[state] = len(chain)
            chain.append(state)
            state = self._jump(0, state)[0]

        edges = self.levels[0]
        join = self.join
        if state in routes:
            distance, suffix, cycle = routes[state]
        else:
            # The first revisited state becomes the common anchor. Store
            # every proper prefix starting there, plus one complete lap.
            prefix, total = [], self.identity
            for s in chain[positions[state]:]:
                prefix.append((s, total))
                edge = edges[s][1]
                total = edge if len(prefix) == 1 else join(total, edge)
            cycle = _Cycle(prefix, total)
            distance, suffix = 0, self.identity

        # Going backward prepends each edge. At the anchor the distance is
        # zero, even though the reverse walk just traversed the cycle.
        for s in reversed(chain):
            if s == state:
                distance, suffix = 0, self.identity
            else:
                edge = edges[s][1]
                suffix = join(edge, suffix) if distance else edge
                distance += 1
            routes[s] = distance, suffix, cycle

    def fold(self, count, state):
        if count == 1:
            return self._jump(0, state)
        key = state, count
        found = self.recent.get(key)
        if found is not None:
            return found
        route = self.route.get(state)
        if route is None and count >= self.states:
            self._discover(state)
            route = self.route[state]
        join = self.join
        if route is not None and count >= route[0]:
            distance, value, cycle = route
            laps, rest = divmod(count - distance, len(cycle.prefix))
            end, partial = cycle.prefix[rest]
            if laps:
                full = cycle.product(laps, join)
                value = join(value, full) if distance else full
            if rest:
                value = join(value, partial) if distance or laps else partial
        else:
            # Stay within the requested prefix on short, unfamiliar runs.
            level = count.bit_length() - 1
            while len(self.levels) <= level:
                self.levels.append({})
            end, value = self._jump(level, state)
            left = count ^ (1 << level)
            while left:
                level = left.bit_length() - 1
                end, part = self._jump(level, end)
                value = join(value, part)
                left ^= 1 << level
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = result = end, value
        return result


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (self.n + width - 1) // width
        self.capacity = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.runs = {}
        self.recent = {}
        self.tree = None
        self.warm = False
        self.entries = 0

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        run = self.runs.get(index)
        if run is None:
            if len(self.runs) == 128:
                del self.runs[next(iter(self.runs))]
            self.runs[index] = run = _Runs(self, index)
        return run.fold(count, state)

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _range(self, node, start, size, lo, hi, state):
        # Callers only visit intersecting nodes. The right edge clips to n.
        whole = lo <= start and (hi == self.n or start + size <= hi)
        if whole:
            slot = self.tree[node]
            if slot is not None:
                if self.states == 1:
                    return slot
                hit = slot.get(state)
                if hit is not None:
                    return hit
        if size == self.width:
            pair = self._raw(max(start, lo), min(start + size, hi), state)
        else:
            half = size >> 1
            mid = start + half
            if lo >= mid:
                pair = self._range(node * 2 + 1, mid, half, lo, hi, state)
            else:
                pair = self._range(node * 2, start, half, lo, hi, state)
                if hi > mid:
                    end, b = self._range(node * 2 + 1, mid, half, lo, hi, pair[0])
                    pair = end, self.join(pair[1], b)
        if whole:
            if self.states == 1:
                self.tree[node] = pair
            elif slot is None:
                self.tree[node] = {state: pair}
            else:
                slot[state] = pair
            self.entries += 1
        return pair

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        if hi - lo < self.width * 2:
            pair = self._raw(lo, hi, state)
        elif not self.warm:
            self.warm = True
            pair = self._raw(lo, hi, state)
        else:
            if self.tree is None:
                self.tree = [None] * (2 * self.capacity)
            pair = self._range(1, 0, self.capacity * self.width, lo, hi, state)
            if self.entries > max(4096, 4 * self.capacity):
                self.tree = None
                self.entries = 0
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for i, item in edits:
            if self.data[i] is item:
                continue
            self.data[i] = item
            self.runs.pop(i, None)
            dirty.add(i // self.width)
        if not dirty:
            return
        self.recent.clear()
        if 2 * len(dirty) >= self.blocks:
            self.tree = None
            self.entries = 0
            self.warm = False
        elif self.tree is not None:
            for block in dirty:
                i = self.capacity + block
                while self.tree[i] is not None:
                    self.entries -= 1 if self.states == 1 else len(self.tree[i])
                    self.tree[i] = None
                    i >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
