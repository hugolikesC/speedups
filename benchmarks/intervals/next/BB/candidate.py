"""Two-sided reuse for pure ordered reductions over trusted inputs."""

from bisect import bisect_left, bisect_right


class _Orbit:
    """One repeated position. Resolve a path only as far as a call needs."""

    def __init__(self, item, index, scan, join, zero):
        self.piece = (item,)
        self.index, self.scan, self.join, self.zero = index, scan, join, zero
        self.edge, self.route, self.answers = {}, {}, {}

    def step(self, state):
        hit = self.edge.get(state)
        if hit is None:
            hit = self.edge[state] = self.scan(self.piece, self.index, state)
        return hit

    def resolve(self, start, count):
        path, seen = [], {}
        s = start
        while s not in self.route and s not in seen:
            if len(path) == count:
                return
            seen[s] = len(path)
            path.append(s)
            s = self.step(s)[0]
        join = self.join
        if s in seen:
            # Rotate once to a fixed anchor. Tail and remainder must stay
            # on their respective sides of the whole-cycle powers.
            part = self.zero
            prefixes = [(s, part)]
            for q in path[seen[s]:]:
                end, value = self.edge[q]
                part = join(part, value)
                prefixes.append((end, part))
            self.route[s] = 0, self.zero, (prefixes, [part], {})
        distance, lead, cycle = self.route[s]
        for q in reversed(path):
            if q == s:
                distance, lead = 0, self.zero
            else:
                distance += 1
                lead = join(self.edge[q][1], lead)
                self.route[q] = distance, lead, cycle

    def run(self, start, count):
        if count == 1:
            return self.step(start)
        key = start, count
        hit = self.answers.get(key)
        if hit is not None:
            return hit
        join = self.join
        route = self.route.get(start)
        if route is None and count > 3:
            self.resolve(start, count)
            route = self.route.get(start)
        if route is None or count < route[0]:
            s, value = self.step(start)
            for _ in range(count - 1):
                s, next_part = self.step(s)
                value = join(value, next_part)
        else:
            distance, value, (prefixes, powers, rounds) = route
            turns, rem = divmod(count - distance, len(prefixes) - 1)
            if turns:
                # Different initial states often share the same whole turns.
                if turns not in rounds:
                    if len(rounds) >= 64:
                        rounds.clear()
                    bit = turns.bit_length() - 1
                    while len(powers) <= bit:
                        powers.append(join(powers[-1], powers[-1]))
                    middle = powers[bit]
                    rest = turns - (1 << bit)
                    while rest:
                        bit = rest.bit_length() - 1
                        middle = join(middle, powers[bit])
                        rest -= 1 << bit
                    rounds[turns] = middle
                value = join(value, rounds[turns]) if distance else rounds[turns]
            s, last = prefixes[rem]
            if rem:
                value = join(value, last)
        if len(self.answers) >= 128:
            self.answers.clear()
        result = self.answers[key] = s, value
        return result


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.zero = scan, join, identity
        self.width, self.single = width, states == 1
        self.blocks = (self.n + width - 1) // width
        self.size = 1 << max(0, self.blocks - 1).bit_length()
        self.limit = max(1024, 4 * self.blocks)
        self.clear()

    def clear(self):
        self.recent, self.arms, self.orbits = {}, {}, {}
        self.marks = 0
        self.tree = self.last = self.hole = None
        self.dirty = set()

    def raw(self, lo, hi, state):
        piece = self.data[lo:hi]
        if type(piece) is list:
            piece = tuple(piece)
        return self.scan(piece, lo, state)

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.zero
        machine = self.orbits.get(index)
        if machine is None:
            if len(self.orbits) >= 128:
                self.orbits.clear()
            machine = _Orbit(self.data[index], index, self.scan, self.join, self.zero)
            self.orbits[index] = machine
        return machine.run(state, count)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        changed = False
        for i, item in edits:
            if self.data[i] is item:
                continue
            self.data[i] = item
            self.orbits.pop(i, None)
            if self.single:
                self.dirty.add(i // self.width)
            if self.arms:
                if self.single and len(edits) <= len(self.arms):
                    self.trim(i)
                else:
                    self.arms.clear()
                    self.marks = 0
            changed = True
        if changed:
            self.recent.clear()

    def trim(self, index):
        # At each scale just one pivot can have reached this position.
        half = 1 << (self.width.bit_length() - 1)
        while half < self.n:
            pivot = (index & -(half << 1)) + half
            left = index < pivot
            key = pivot, left, 0
            cached = self.arms.get(key)
            if cached is not None:
                ends, parts = cached
                safe = pivot - index - 1 if left else index - pivot
                cut = bisect_right(ends, safe)
                self.marks -= len(ends) - cut
                if cut == 1:
                    del self.arms[key]
                else:
                    del ends[cut:]
                    del parts[cut:]
            half <<= 1

    def extend(self, pivot, left, start, stop, pair):
        if left:
            part = self.raw(pivot - stop, pivot - start, 0)
            return part if not start else (0, self.join(part[1], pair[1]))
        part = self.raw(pivot + start, pivot + stop, pair[0])
        return part if not start else (part[0], self.join(pair[1], part[1]))

    def arm(self, pivot, left, reach, state):
        key = pivot, left, state
        cache = self.arms.get(key)
        if cache is None:
            cache = self.arms[key] = ([0], [(state, self.zero)])
        ends, parts = cache
        j = bisect_left(ends, reach)
        if j < len(ends) and ends[j] == reach:
            return parts[j]
        a, pair = ends[j - 1], parts[j - 1]
        # A retreat into an unindexed gap gets a shorter checkpoint too.
        # A later endpoint can reuse it or fall into the smaller inner gap.
        if j < len(ends) and reach - a > 2 * self.width:
            mid = (a + reach) // 2
            pair = self.extend(pivot, left, a, mid, pair)
            ends.insert(j, mid)
            parts.insert(j, pair)
            a, j = mid, j + 1
            self.marks += 1
        pair = self.extend(pivot, left, a, reach, pair)
        ends.insert(j, reach)
        parts.insert(j, pair)
        self.marks += 1
        return pair

    def range_pair(self, lo, hi, state):
        top = hi - 1
        bit = 1 << ((lo ^ top).bit_length() - 1)
        pivot = top & -bit
        if self.single:
            a = self.arm(pivot, True, pivot - lo, 0)
        else:
            # Prepending can change the incoming state of the cached part.
            key = lo, pivot, state
            a = self.recent.get(key)
            if a is None:
                a = self.recent[key] = self.raw(lo, pivot, state)
        b = self.arm(pivot, False, hi - pivot, a[0])
        if self.marks >= self.limit:
            self.arms.clear()
            self.marks = 0
        return b[0], self.join(a[1], b[1])

    def leaf(self, block):
        start = block * self.width
        return self.raw(start, min(self.n, start + self.width), 0)

    def whole(self):
        # Only used for an edited stateless array.
        dirty = self.dirty
        tree = self.tree
        if not dirty:
            return tree[1] if tree is not None else self.raw(0, self.n, 0)
        if 2 * len(dirty) >= self.blocks:
            self.tree = self.last = self.hole = None
            dirty.clear()
            return self.raw(0, self.n, 0)
        one = next(iter(dirty)) if len(dirty) == 1 else None
        base, join = self.size, self.join
        if one is not None and one == self.last and tree is not None:
            # All siblings on this path are clean. Keep the hole dirty
            # until a second block changes, so the tree can catch up.
            if self.hole is None:
                left = right = self.zero
                i = base + one
                while i > 1:
                    if i & 1:
                        left = join(tree[i - 1][1], left)
                    else:
                        right = join(right, tree[i + 1][1])
                    i >>= 1
                self.hole = left, right
            left, right = self.hole
            return 0, join(join(left, self.leaf(one)[1]), right)

        self.hole, self.last = None, one
        if tree is None:
            tree = self.tree = [(0, self.zero)] * (2 * base)
            for block in range(self.blocks):
                tree[base + block] = self.leaf(block)
            for i in range(base - 1, 0, -1):
                tree[i] = 0, join(tree[i + i][1], tree[i + i + 1][1])
        else:
            for block in dirty:
                tree[base + block] = self.leaf(block)
            if one is not None:
                i = (base + one) >> 1
                while i:
                    tree[i] = 0, join(tree[i + i][1], tree[i + i + 1][1])
                    i >>= 1
            else:
                parents = {(base + b) >> 1 for b in dirty}
                while parents:
                    for i in parents:
                        tree[i] = 0, join(tree[i + i][1], tree[i + i + 1][1])
                    parents = {i >> 1 for i in parents if i > 1}
        dirty.clear()
        return tree[1]

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.zero
        key = lo, hi, state
        result = self.recent.get(key)
        if result is not None:
            return result
        if lo == 0 and hi == self.n:
            if self.single and type(self.data) is list:
                result = self.whole()
            else:
                result = self.raw(lo, hi, state)
        elif hi - lo <= self.width:
            result = self.raw(lo, hi, state)
        else:
            result = self.range_pair(lo, hi, state)
        if len(self.recent) >= 512:
            self.recent.clear()
        self.recent[key] = result
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)
