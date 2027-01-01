"""Bounded disjoint interval summaries for trusted, immutable scan inputs."""


class _Crossings:
    """Keep up to eight dyadic midpoints per scale and grow both sides lazily."""

    __slots__ = ("step", "blocks", "arms", "edges", "edge_blocks", "recent_edit", "focus")

    def __init__(self, n, step):
        self.step = step
        self.blocks = {}
        self.arms = [{} for _ in range((n // step).bit_length())]
        self.edges = {}
        self.edge_blocks = set()
        self.recent_edit = self.focus = None

    def _block(self, owner, i, stride=1):
        # An aligned group of eight has a distinct negative key.
        key = i if stride == 1 else ~(i >> 3)
        pair = self.blocks.get(key)
        if pair is None:
            start = i * self.step
            pair = owner.raw(start, start + self.step * stride)
            self.blocks[key] = pair
        return pair

    def _side(self, owner, side, boundary, length, left):
        # Entry k-1 covers k blocks outwards from the boundary. A cold jump
        # leaves holes. Back up at most seven slots to refine a requested one.
        if length <= len(side) and side[length - 1] is not None:
            return side[length - 1][1]
        k = min(length, len(side))
        while k and side[k - 1] is None:
            k -= 1
        while k < length:
            edge = boundary - k if left else boundary + k
            stride = 8 if length - k >= 8 and edge % 8 == 0 else 1
            pair = self._block(owner, edge - stride if left else edge, stride)
            if k:
                prev = side[k - 1][1]
                value = owner.join(pair[1], prev) if left else owner.join(prev, pair[1])
                pair = 0, value
            k += stride
            if k > len(side):
                if stride > 1:
                    side.extend((None,) * (k - len(side) - 1))
                side.append(pair)
            else:
                side[k - 1] = pair
        return side[length - 1][1]

    def _edge(self, owner, key, start, end):
        # A left endpoint fixes the next block boundary, and conversely.
        pair = self.edges.get(key)
        if pair is None:
            pair = owner.raw(start, end)
            if len(self.edges) >= 256:
                self.edges.clear()
                self.edge_blocks.clear()
            self.edge_blocks.add(start // self.step)
            self.edges[key] = pair
        return pair[1]

    def query(self, owner, lo, hi):
        w, join = self.step, owner.join
        first, last = (lo + w - 1) // w, hi // w - 1
        focus = self.focus
        if focus is not None and first <= focus[0] <= last:
            # Isolate a frequently changed block from both cumulative sides.
            pivot, left, right = focus
            stop = pivot + 1
        else:
            # The highest differing bit separates the two endpoint blocks.
            h = (first ^ last).bit_length() - 1
            if h < 0:
                pivot, stop, left, right = first, first + 1, (), ()
            else:
                pivot = stop = (last >> h) << h
                bank = self.arms[h]
                cell = bank.get(pivot)
                if cell is None:
                    if len(bank) == 8:
                        del bank[next(iter(bank))]
                    bank[pivot] = cell = ([], [])
                left, right = cell
        a, b = pivot - first, last - stop + 1
        if a:
            prefix = self._side(owner, left, pivot, a, True)
        if b:
            suffix = self._side(owner, right, stop, b, False)
        if pivot == stop:
            total = join(prefix, suffix)
        else:
            total = self._block(owner, pivot)[1]
            if a:
                total = join(prefix, total)
            if b:
                total = join(total, suffix)
        if lo % w:
            total = join(self._edge(owner, lo, lo, first * w), total)
        if hi % w:
            total = join(total, self._edge(owner, ~hi, (last + 1) * w, hi))
        return 0, total

    def invalidate(self, dirty):
        if not self.edge_blocks.isdisjoint(dirty):
            self.edges.clear()
            self.edge_blocks.clear()
        single = next(iter(dirty)) if len(dirty) == 1 else None
        if single is not None and single == self.recent_edit:
            if self.focus is None or self.focus[0] != single:
                self.focus = (single, [], [])
        self.recent_edit = single
        for i in dirty:
            fine = self.blocks.pop(i, None)
            coarse = self.blocks.pop(~(i >> 3), None)
            if fine is None and coarse is None:
                continue
            if self.focus is not None:
                p, left, right = self.focus
                if i < p:
                    del left[p - i - 1:]
                elif i > p:
                    del right[i - p - 1:]
            for h, bank in enumerate(self.arms):
                if not bank:
                    continue
                pivot = ((i >> (h + 1)) * 2 + 1) << h
                cell = bank.get(pivot)
                if cell is not None:
                    delta = i - pivot
                    side, offset = (cell[0], ~delta) if delta < 0 else (cell[1], delta)
                    if offset < len(side):
                        del side[offset:]


class _Orbit:
    """One exact step per reached state. Share the doubling table for a whole cycle."""

    __slots__ = ("atom", "index", "scan", "join", "unit", "steps", "routes", "recent")

    def __init__(self, owner, index):
        self.atom = (owner.items[index],)
        self.index, self.scan, self.join = index, owner.scan, owner.join
        self.unit = owner.identity
        self.steps, self.routes, self.recent = {}, {}, {}

    def _one(self, state):
        pair = self.steps.get(state)
        if pair is None:
            self.steps[state] = pair = self.scan(self.atom, self.index, state)
        return pair

    def _discover(self, state, limit):
        order, seen = [], {}
        while state not in self.routes and state not in seen:
            if len(order) == limit:
                return
            seen[state] = len(order)
            order.append(state)
            state = self._one(state)[0]
        if state in seen:
            # The repeated state anchors a new cycle. All prefixes start there.
            prefix = [(state, self.unit)]
            for x in order[seen[state]:]:
                end, value = self.steps[x]
                if len(prefix) > 1:
                    value = self.join(prefix[-1][1], value)
                prefix.append((end, value))
            self.routes[state] = (0, self.unit, prefix, [prefix[-1][1]])
        route = self.routes[state]
        for x in reversed(order):
            if x == state:
                route = self.routes[state]  # The anchor needs no steps to itself.
                continue
            distance, head, prefix, powers = route
            start = self.steps[x][1]
            head = self.join(start, head) if distance else start
            self.routes[x] = route = distance + 1, head, prefix, powers

    def _apply(self, state, count):
        route = self.routes.get(state)
        if route is None:
            self._discover(state, count)
            route = self.routes.get(state)
        if route is None or count < route[0]:
            # Stopped before the anchor. All needed single steps are available.
            end, total = self.steps[state]
            for _ in range(count - 1):
                end, value = self.steps[end]
                total = self.join(total, value)
            return end, total

        distance, head, prefix, powers = route
        if count == distance:
            return prefix[0][0], head
        cycles, rest = divmod(count - distance, len(prefix) - 1)
        end, total = prefix[rest]
        while len(powers) < cycles.bit_length():
            powers.append(self.join(powers[-1], powers[-1]))
        if not rest:
            k = cycles.bit_length() - 1
            total = powers[k]
            cycles -= 1 << k
        while cycles:
            k = cycles.bit_length() - 1
            total = self.join(powers[k], total)
            cycles -= 1 << k
        return end, self.join(head, total) if distance else total

    def apply(self, state, count):
        if count == 1:
            return self._one(state)
        key = state, count
        result = self.recent.get(key)
        if result is None:
            if len(self.recent) >= 128:
                self.recent.clear()
            self.recent[key] = result = self._apply(state, count)
        return result


class _Engine:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.base, self.items, self.n = base, items, len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.step = max(1, width // 8)
        self.clear()

    def clear(self):
        self.multi = self.cross = self.last = self.whole = self.levels = None
        self.recent, self.orbits = {}, {}
        self.dirty = set()
        self.window = None
        self.budget = self.n if type(self.items) is list else 0

    def raw(self, lo, hi, state=0):
        return self.scan(tuple(self.items[lo:hi]), lo, state)

    def _full(self):
        """Use a compact tournament for sparse changes to whole-range queries."""
        n, w, join, dirty = self.n, self.width, self.join, self.dirty
        if not dirty or len(dirty) * 2 >= (n + w - 1) // w:
            self.levels = None
            result = self.scan(tuple(self.items), 0, 0)
        elif self.levels is None:
            layer = [self.raw(i, i + w)[1] for i in range(0, n, w)]
            levels = [layer]
            while len(layer) > 1:
                up = [join(layer[j - 1], layer[j]) for j in range(1, len(layer), 2)]
                if len(layer) & 1:
                    up.append(layer[-1])
                levels.append(up)
                layer = up
            self.levels = levels
            result = 0, layer[0]
        else:
            layer = self.levels[0]
            for j in dirty:
                layer[j] = self.raw(j * w, (j + 1) * w)[1]
            for up in self.levels[1:]:
                dirty = {i >> 1 for i in dirty}
                for j in dirty:
                    i = 2 * j
                    up[j] = join(layer[i], layer[i + 1]) if i + 1 < len(layer) else layer[i]
                layer = up
            result = 0, layer[0]
        self.dirty.clear()
        self.whole = result
        return result

    def _stateful(self, lo, hi, state):
        if hi - lo < 2 * self.width:
            return self.raw(lo, hi, state)
        if self.multi is None:
            # After edits, defer copying the full array until enough long misses.
            if self.budget > 0:
                self.budget -= hi - lo
                return self.raw(lo, hi, state)
            self.multi = self.base(tuple(self.items), self.scan, self.join, self.identity,
                                   width=self.width, states=self.states)
        return self.multi.query(lo, hi, state)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if lo == 0 and hi == self.n and self.states == 1:
            return self.whole if self.whole is not None else self._full()

        key = lo, hi, state
        result = self.recent.get(key)
        if result is None:
            last = self.last
            if (last is not None and hi >= last[1]
                    and (lo < last[0] or lo == last[0] and state == last[2])
                    and (self.cross is None or last[0] - lo + hi - last[1] <= 2 * self.step)):
                start, end, entry, (out, total) = last
                if lo < start:
                    incoming, prefix = self.raw(lo, start, state)
                    if incoming != entry:
                        # The old middle cannot be reused under a different state.
                        out, total = self._stateful(start, hi, incoming)
                        end = hi
                    total = self.join(prefix, total)
                if end < hi:
                    out, tail = self.raw(end, hi, out)
                    total = self.join(total, tail)
                result = out, total
            elif self.states > 1:
                result = self._stateful(lo, hi, state)
            elif (hi - lo < 2 * self.step or
                  (self.cross is None and (self.window is None or
                   lo >= self.window[1] or hi <= self.window[0]))):
                result = self.raw(lo, hi)
            else:
                if self.cross is None:
                    self.cross = _Crossings(self.n, self.step)
                result = self.cross.query(self, lo, hi)
            if len(self.recent) >= 256:
                self.recent.clear()
            self.recent[key] = result
        self.last = lo, hi, state, result
        if self.cross is None:
            self.window = lo, hi
        return result

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        machine = self.orbits.get(index)
        if machine is None:
            if len(self.orbits) >= 64:
                self.orbits.clear()
            self.orbits[index] = machine = _Orbit(self, index)
        return machine.apply(state, count)

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        affected = set()
        changed = False
        for i, value in edits:
            if self.items[i] is value:
                continue
            changed = True
            self.items[i] = value
            if self.last is not None and self.last[0] <= i < self.last[1]:
                self.last = None
            self.orbits.pop(i, None)
            if self.states == 1:
                self.dirty.add(i // self.width)
            if self.cross is not None:
                affected.add(i // self.step)
        if changed:
            self.whole = self.multi = None
            self.budget = self.n
            self.recent.clear()
            if affected:
                if len(affected) * 2 >= self.n // self.step:
                    self.cross = None
                else:
                    self.cross.invalidate(affected)


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
