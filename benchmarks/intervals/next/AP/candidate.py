"""Structural reuse for ordered reductions and repeated state transitions."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


def _combine(a, b, join):
    # Missing *pairs* denote absent spans. A contribution may itself be None.
    if a is None:
        return b
    if b is None:
        return a
    return b[0], join(a[1], b[1])


class _Sides:
    """Grow adjacent left and right folds at each requested binary separator."""

    def __init__(self, step):
        self.step = step
        self.leaves = {}
        self.cuts = {}
        self.size = 0

    def leaf(self, block, raw):
        pair = self.leaves.get(block)
        if pair is None:
            start = block * self.step
            pair = self.leaves[block] = raw(start, start + self.step, 0)
        return pair

    def query(self, lo, hi, raw, join):
        w = self.step
        first, stop = (lo + w - 1) // w, hi // w
        if stop == first + 1:
            pair = self.leaf(first, raw)
        else:
            # Highest differing bit separates the outermost complete tiles.
            last = stop - 1
            shift = (first ^ last).bit_length() - 1
            mid = (last >> shift) << shift
            sides = self.cuts.get(mid)
            if sides is None:
                sides = self.cuts[mid] = ([], [])
            left, right = sides
            a, b = mid - first, stop - mid
            while len(left) < a:
                p = self.leaf(mid - len(left) - 1, raw)
                left.append(_combine(p, left[-1], join) if left else p)
                self.size += 1
            while len(right) < b:
                p = self.leaf(mid + len(right), raw)
                right.append(_combine(right[-1], p, join) if right else p)
                self.size += 1
            pair = _combine(left[a - 1], right[b - 1], join)
        if lo < first * w:
            pair = _combine(raw(lo, first * w, 0), pair, join)
        if hi > stop * w:
            pair = _combine(pair, raw(stop * w, hi, 0), join)
        return pair


class _Window:
    """One recurring span. Collapse the siblings of a recurring dirty leaf."""

    def __init__(self, lo, hi, answer, width):
        self.lo, self.hi, self.w = lo, hi, width
        self.count = (hi - lo + width - 1) // width
        self.start = 1 << (self.count - 1).bit_length()
        self.answer = answer
        self.tree = self.last = self.context = None
        self.dirty = set()

    def read(self, raw, join):
        dirty = self.dirty
        if not dirty:
            return self.answer
        single = next(iter(dirty)) if len(dirty) == 1 else None
        base, tree = self.start, self.tree
        if tree is None:
            tree = self.tree = [None] * (base * 2)
            for j in range(self.count):
                lo = self.lo + j * self.w
                tree[base + j] = raw(lo, min(lo + self.w, self.hi), 0)
            for i in range(base - 1, 0, -1):
                tree[i] = _combine(tree[2*i], tree[2*i + 1], join)
            self.answer = tree[1]
        elif single is not None and single == self.last:
            if self.context is None:
                i = base + single
                before = after = None
                while i > 1:
                    if i & 1:
                        before = _combine(tree[i - 1], before, join)
                    else:
                        after = _combine(after, tree[i + 1], join)
                    i >>= 1
                self.context = before, after
            before, after = self.context
            lo = self.lo + single * self.w
            middle = raw(lo, min(lo + self.w, self.hi), 0)
            self.answer = _combine(_combine(before, middle, join), after, join)
        else:
            if self.context is not None:
                # The bypassed path is still stale. Repair it on leaving.
                dirty.add(self.last)
                self.context = None
            parents = set()
            for j in dirty:
                lo = self.lo + j * self.w
                tree[base + j] = raw(lo, min(lo + self.w, self.hi), 0)
                parents.add((base + j) >> 1)
            while len(parents) > 1:
                for i in parents:
                    tree[i] = _combine(tree[2*i], tree[2*i + 1], join)
                parents = {i >> 1 for i in parents}
            # Once dirty paths have met there are no more duplicates.
            i = parents.pop()
            while i:
                tree[i] = _combine(tree[2*i], tree[2*i + 1], join)
                i >>= 1
            self.answer = tree[1]
        self.last = single
        dirty.clear()
        return self.answer


class _Cycle:
    """Share a single lap and its powers across all starts in a component."""

    def __init__(self, path, steps, join):
        prefix = []
        pair = None
        for s in path:
            pair = _combine(pair, steps[s], join)
            prefix.append(pair)
        self.prefix = prefix
        self.powers = [pair]
        self.products = {1: pair}

    def finish(self, remaining, pair, join):
        laps, tail = divmod(remaining, len(self.prefix))
        if laps:
            product = self.products.get(laps)
            if product is None:
                level = 0
                product = None
                k = laps
                while k:
                    if level == len(self.powers):
                        p = self.powers[-1]
                        self.powers.append(_combine(p, p, join))
                    if k & 1:
                        product = _combine(product, self.powers[level], join)
                    k >>= 1
                    level += 1
                # Different distances to the anchor can give two nearby
                # quotients even for identical requests from different states.
                if len(self.products) >= 8:
                    self.products.clear()
                self.products[laps] = product
            pair = _combine(pair, product, join)
        if tail:
            pair = _combine(pair, self.prefix[tail - 1], join)
        return pair


class _Orbit:
    """Partial functional graph for one absolute item position."""

    def __init__(self, index, item):
        self.index, self.piece = index, (item,)
        self.steps = {}
        self.routes = {}

    def step(self, state, scan):
        p = self.steps.get(state)
        if p is None:
            p = self.steps[state] = scan(self.piece, self.index, state)
        return p

    def run(self, start, count, scan, join):
        routes = self.routes
        if count > 4 and start not in routes:
            seen, path = {}, []
            s = start
            while len(path) < count and s not in routes:
                if s in seen:
                    loop = _Cycle(path[seen[s]:], self.steps, join)
                    routes[s] = loop, 0, None
                    break
                seen[s] = len(path)
                path.append(s)
                s = self.step(s, scan)[0]
            if s in routes:
                # Attach the cycle's other states and all incoming paths to
                # the same anchor. Contributions always face forward.
                for t in reversed(path):
                    if t not in routes:
                        one = self.steps[t]
                        loop, distance, suffix = routes[one[0]]
                        routes[t] = loop, distance + 1, _combine(one, suffix, join)
        route = routes.get(start)
        if route is not None and count >= route[1]:
            loop, distance, lead = route
            return loop.finish(count - distance, lead, join)

        # Short run, or the requested endpoint precedes the known anchor.
        pair = None
        s = start
        for _ in range(count):
            one = self.step(s, scan)
            pair = _combine(pair, one, join)
            s = one[0]
        return pair


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.stateless = states == 1
        self.width = max(8, width)
        self.tile = max(8, width // 4)
        self.limit = max(16384, 4 * (self.n // self.tile), states)
        self.clear()

    def clear(self):
        self.recent = {}
        self.orbits = {}
        self.steps = self.work = 0
        self.aligned = True
        self.origin = self.prefix = None
        self.last = self.window = self.sides = None

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _save(self, key, answer):
        if len(self.recent) >= 1024:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def _from_origin(self, lo, hi, state):
        # A common incoming state and offset permit sharing a path, even
        # when the state at every intermediate boundary is different.
        origin = lo, state
        if self.origin != origin:
            self.origin, self.prefix = origin, []
            return self._raw(lo, hi, state)
        path, w = self.prefix, self.tile
        full, rest = divmod(hi - lo, w)
        while len(path) < full:
            i = lo + len(path) * w
            s = path[-1][0] if path else state
            piece = self._raw(i, i + w, s)
            path.append(_combine(path[-1], piece, self.join) if path else piece)
        pair = path[full - 1]
        if rest:
            pair = _combine(pair, self._raw(hi - rest, hi, pair[0]), self.join)
        return pair

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        span = hi - lo
        if span < self.tile * 2:
            answer = self._raw(lo, hi, state)
        elif not self.stateless:
            gap = -lo % self.width
            if gap and span - gap >= 2 * self.tile:
                # Nearby starts can reach the same *state* at a shared cut.
                left = self._raw(lo, lo + gap, state)
                right = self._from_origin(lo + gap, hi, left[0])
                answer = _combine(left, right, self.join)
            else:
                answer = self._from_origin(lo, hi, state)
        else:
            window = self.window
            if window is not None and lo == window.lo and hi == window.hi:
                answer = window.read(self._raw, self.join)
            elif self.work >= self.n:
                if self.sides is None:
                    w = self.width if self.aligned and span >= 2*self.width else self.tile
                    self.sides = _Sides(w)
                if span < 2 * self.sides.step:
                    answer = self._raw(lo, hi, 0)
                else:
                    answer = self.sides.query(lo, hi, self._raw, self.join)
                if self.sides.size > self.limit:
                    self.sides = None
                    self.work = 0
            else:
                answer = self._raw(lo, hi, 0)
                if lo % self.width or hi % self.width:
                    self.aligned = False
                self.work += span
            if span >= 4 * self.width:
                self.last = lo, hi, answer
        return self._save(key, answer)

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = ~index, count, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        orbit = self.orbits.get(index)
        if orbit is None:
            orbit = self.orbits[index] = _Orbit(index, self.data[index])
        before = len(orbit.steps)
        if count == 1:
            answer = orbit.step(state, self.scan)
        else:
            answer = orbit.run(state, count, self.scan, self.join)
        self.steps += len(orbit.steps) - before
        if self.steps > self.limit:
            self.orbits.clear()
            self.steps = 0
        return self._save(key, answer)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        cells, orbits = self.data, self.orbits
        w = self.window
        if self.last is not None:
            lo, hi, answer = self.last
            if w is None or lo != w.lo or hi != w.hi:
                w = _Window(lo, hi, answer, self.width)
        changed = False
        for pos, item in edits:
            if cells[pos] is item:
                continue
            cells[pos] = item
            changed = True
            if orbits:
                old = orbits.pop(pos, None)
                if old is not None:
                    self.steps -= len(old.steps)
            if w is not None and w.lo <= pos < w.hi:
                w.dirty.add((pos - w.lo) // w.w)
                if 2 * len(w.dirty) >= w.count:
                    w = None
        if changed:
            self.window = w
            self.last = self.sides = None
            self.origin = self.prefix = None
            self.aligned = True
            self.work = 0
            self.recent.clear()
