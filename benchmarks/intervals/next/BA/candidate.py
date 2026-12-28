"""Ordered interval summaries anchored at cuts and at cycle boundaries."""


class _Cycle:
    """Use one phase as the cut for every rotation of a deterministic cycle."""

    def __init__(self, phases, edges, join):
        self.phases = phases
        prefix = [edges[phases[0]][1]]
        for i in range(1, len(phases)):
            prefix.append(join(prefix[-1], edges[phases[i]][1]))
        self.prefix = prefix
        self.powers = [prefix[-1]]
        self.whole = {}

    def laps(self, rounds, join):
        # Different entry phases can share the entire middle of a run.
        if rounds in self.whole:
            return self.whole[rounds]
        powers = self.powers
        level = rounds.bit_length() - 1
        while len(powers) <= level:
            powers.append(join(powers[-1], powers[-1]))
        value = powers[level]
        rest = rounds - (1 << level)
        while rest:
            level = rest.bit_length() - 1
            value = join(value, powers[level])
            rest -= 1 << level
        if len(self.whole) >= 16:
            self.whole.clear()
        self.whole[rounds] = value
        return value

    def finish(self, length, lead, total, join):
        rounds, extra = divmod(length - lead, len(self.phases))
        if rounds:
            whole = self.laps(rounds, join)
            total = join(total, whole) if lead else whole
        if extra:
            tail = self.prefix[extra - 1]
            total = join(total, tail) if length > extra else tail
        return self.phases[extra], total


class _Orbit:
    """Store one-step edges and paths to known cycle cuts for one offset."""

    def __init__(self, index, item, scan, join):
        self.index = index
        self.piece = (item,)
        self.scan = scan
        self.join = join
        self.edges = {}
        self.paths = {}
        self.answers = {}

    def step(self, state):
        edge = self.edges.get(state)
        if edge is None:
            edge = self.edges[state] = self.scan(self.piece, self.index, state)
        return edge

    def discover(self, start, length):
        path, seen = [], {}
        state = start
        while state not in self.paths and state not in seen:
            if len(path) == length:
                return
            seen[state] = len(path)
            path.append(state)
            state = self.step(state)[0]

        if state in seen:
            cut = seen[state]
            cycle = _Cycle(path[cut:], self.edges, self.join)
            # The zero-length path's placeholder is never passed to join.
            self.paths[state] = (0, None, cycle)
            for i in range(len(path) - 1, cut, -1):
                self.attach(path[i])
            del path[cut:]
        for s in reversed(path):
            self.attach(s)

    def attach(self, state):
        after, value = self.edges[state]
        distance, rest, cycle = self.paths[after]
        if distance:
            value = self.join(value, rest)
        self.paths[state] = distance + 1, value, cycle

    def run(self, state, length):
        if length == 1:
            return self.step(state)
        key = state, length
        hit = self.answers.get(key)
        if hit is not None:
            return hit
        if length > 4 and state not in self.paths:
            self.discover(state, length)
        path = self.paths.get(state)
        if path is not None and length >= path[0]:
            result = path[2].finish(length, path[0], path[1], self.join)
        else:
            state, total = self.step(state)
            for _ in range(length - 1):
                state, value = self.step(state)
                total = self.join(total, value)
            result = state, total
        if len(self.answers) >= 64:
            self.answers.clear()
        self.answers[key] = result
        return result


class _Interval:
    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.w = width
        self.single = states == 1
        self.limit = max(256, len(items) // width)
        self.clear()

    def clear(self):
        self.last = self.reply = self.tree = self.wings = None
        self.span = self.previous_span = None
        self.dirty = set()
        self.recent = {}
        self.leaves = {}
        self.arms = {}
        self.ends = {}
        self.orbits = {}

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        orbit = self.orbits.get(index)
        if orbit is None:
            if len(self.orbits) >= 128:
                self.orbits.clear()
            orbit = _Orbit(index, self.items[index], self.scan, self.join)
            self.orbits[index] = orbit
        return orbit.run(state, count)

    def replace(self, edits):
        if not edits:
            return
        data = self.items
        if type(data) is tuple:
            data = self.items = list(data)
        w, dirty, orbits, leaves = self.w, self.dirty, self.orbits, self.leaves
        first, stop = self.span or (len(data), 0)
        for position, value in edits:
            if data[position] is value:
                continue
            data[position] = value
            if position < first:
                first = position
            if position >= stop:
                stop = position + 1
            block = position // w
            dirty.add(block)
            if leaves:
                leaves.pop(block, None)
            if orbits:
                orbits.pop(position, None)
        if dirty:
            self.span = first, stop
            self.recent.clear()
            self.arms.clear()
            self.ends.clear()

    def raw(self, lo, hi, state):
        page = self.items[lo:hi]
        if type(page) is not tuple:
            page = tuple(page)
        return self.scan(page, lo, state)

    def arm(self, pivot, endpoint, direction):
        # Stateless only. Cache reductions outward on each side of a fixed cut.
        key = pivot, endpoint
        if key in self.ends:
            return self.ends[key]
        width = self.w
        boundary = pivot * width
        count, partial = divmod(abs(endpoint - boundary), width)
        if not count:
            result = self.raw(min(endpoint, boundary), max(endpoint, boundary), 0)[1]
        else:
            arm = self.arms.setdefault((pivot, direction), [])
            while len(arm) < count:
                b = pivot + len(arm) if direction > 0 else pivot - len(arm) - 1
                if b not in self.leaves:
                    self.leaves[b] = self.raw(b * width, (b + 1) * width, 0)[1]
                value = self.leaves[b]
                if arm:
                    value = (self.join(arm[-1], value) if direction > 0
                             else self.join(value, arm[-1]))
                arm.append(value)
            result = arm[count - 1]
            if partial:
                if direction > 0:
                    result = self.join(result, self.raw(endpoint - partial, endpoint, 0)[1])
                else:
                    result = self.join(self.raw(endpoint, endpoint + partial, 0)[1], result)
        if len(self.ends) >= 2 * self.limit:
            self.ends.clear()
        self.ends[key] = result
        return result

    def crossing(self, lo, hi):
        a, b = lo // self.w, (hi - 1) // self.w
        level = (a ^ b).bit_length() - 1
        pivot = (b >> level) << level
        return 0, self.join(self.arm(pivot, lo, -1), self.arm(pivot, hi, 1))

    def forward(self, lo, hi, state):
        # Unknown incoming states forbid growing a suffix backward. Round
        # both ends inward and share a bounded number of aligned interior runs.
        step = self.w << max(0, ((hi - lo) // self.w).bit_length() - 4)
        cut = (lo // step + 1) * step
        state, total = self.raw(lo, cut, state)
        while cut + step <= hi:
            key = cut, cut + step, state
            result = self.recent.get(key)
            if result is None:
                result = self.recent[key] = self.raw(cut, cut + step, state)
            state, value = result
            total = self.join(total, value)
            cut += step
        if cut < hi:
            state, value = self.raw(cut, hi, state)
            total = self.join(total, value)
        return state, total

    def repair(self, lo, hi, state):
        # Preserve both stationary sides of a recurrent edited interval.
        first, stop = self.span
        if stop <= lo or hi <= first:
            return self.reply
        w = self.w
        a, b = lo // w, (hi - 1) // w
        dirty = {i - a for i in self.dirty if a <= i <= b}
        if not dirty:
            return self.reply
        size = b - a + 1
        if 2 * len(dirty) >= size:
            self.wings = self.tree = None
            return self.raw(lo, hi, state)
        left = max(lo, (a + min(dirty)) * w)
        right = min(hi, (a + max(dirty) + 1) * w)
        wings = self.wings
        if wings is not None and wings[0] <= first and stop <= wings[1]:
            left, right, pre, incoming, post = wings
        elif self.tree is None and right - left <= 2 * w and wings is None:
            if self.span == self.previous_span:
                left, right = max(first, lo), min(stop, hi)
            pre = self.raw(lo, left, state) if left > lo else None
            incoming = post = None
        else:
            self.wings = None
            if not self.single:
                return self.raw(lo, hi, state)
            return self.patch_tree(lo, hi, a, size, dirty)

        q, total = self.raw(left, right, state if pre is None else pre[0])
        if pre is not None:
            total = self.join(pre[1], total)
        if right < hi:
            if incoming != q:
                post = self.raw(right, hi, q)
                incoming = q
            q, total = post[0], self.join(total, post[1])
        self.wings = left, right, pre, incoming, post
        return q, total

    def patch_tree(self, lo, hi, a, size, dirty):
        # The two outer leaves can be clipped. Only stateless spans use this.
        join, w = self.join, self.w
        tree = self.tree
        if tree is None:
            row = [self.raw(max(lo, i * w), min(hi, (i + 1) * w), 0)[1]
                   for i in range(a, a + size)]
            tree = self.tree = [row]
            while len(row) > 1:
                parents = [join(row[i], row[i + 1]) for i in range(0, len(row) - 1, 2)]
                if len(row) & 1:
                    parents.append(row[-1])
                tree.append(parents)
                row = parents
        else:
            row = tree[0]
            for i in dirty:
                start = (a + i) * w
                row[i] = self.raw(max(start, lo), min(start + w, hi), 0)[1]
            for parents in tree[1:]:
                dirty = {i >> 1 for i in dirty}
                for p in dirty:
                    j = p << 1
                    parents[p] = join(row[j], row[j + 1]) if j + 1 < len(row) else row[j]
                row = parents
        return 0, tree[-1][0]

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        old, key = self.last, (lo, hi, state)
        if old == key:
            if not self.dirty:
                return self.reply
            result = self.repair(lo, hi, state)
        else:
            self.tree = self.wings = None
            result = self.recent.get(key)
            if result is None:
                if (old is not None and not self.dirty and lo <= old[0] and hi >= old[1]
                        and state == old[2] and (self.single or lo == old[0])):
                    q, total = self.reply
                    if lo < old[0]:
                        total = self.join(self.raw(lo, old[0], state)[1], total)
                    if hi > old[1]:
                        q, value = self.raw(old[1], hi, q)
                        total = self.join(total, value)
                    result = q, total
                elif hi - lo > 2 * self.w and self.recent:
                    result = self.crossing(lo, hi) if self.single else self.forward(lo, hi, state)
                else:
                    result = self.raw(lo, hi, state)
        self.previous_span, self.span = self.span, None
        self.dirty.clear()
        self.last, self.reply = key, result
        if len(self.recent) >= self.limit:
            self.recent.clear()
        self.recent[key] = result
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Interval(items, scan, join, identity, width, states)
