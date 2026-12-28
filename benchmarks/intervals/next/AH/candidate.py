"""Amortize ordered reductions over blocks and deterministic state orbits."""


class _Repeater:
    """One position. A route stores an ordered path to a shared cycle entry."""

    __slots__ = ("item", "index", "scan", "join", "zero", "steps", "routes", "answers")

    def __init__(self, engine, index):
        self.item = (engine.data[index],)
        self.index = index
        self.scan = engine.scan
        self.join = engine.join
        self.zero = engine.zero
        self.steps = {}
        self.routes = {}
        self.answers = {}

    def discover(self, state, count):
        path, seen = [], {}
        steps, routes, join = self.steps, self.routes, self.join
        while state not in routes and state not in seen:
            if len(path) == count:
                return
            seen[state] = len(path)
            path.append(state)
            edge = steps.get(state)
            if edge is None:
                steps[state] = edge = self.scan(self.item, self.index, state)
            state = edge[0]

        if state in seen:
            # Keep a single phase for powering this cycle. Other phases first
            # consume their own suffix to reach that phase.
            first = seen[state]
            loop = path[first:]
            prefix = [(state, self.zero)]
            total = self.zero
            for i, s in enumerate(loop):
                end, value = steps[s]
                total = join(total, value) if i else value
                prefix.append((end, total))
            powers = [prefix.pop()[1]]
            cycle = (prefix, powers, {})
            routes[state] = (0, self.zero, cycle)
            suffix = self.zero
            for d, s in enumerate(reversed(loop[1:]), 1):
                value = steps[s][1]
                suffix = join(value, suffix) if d > 1 else value
                routes[s] = (d, suffix, cycle)
            del path[first:]

        # Also splice an unseen path into an already known orbit.
        distance, cost, cycle = routes[state]
        for s in reversed(path):
            value = steps[s][1]
            cost = join(value, cost) if distance else value
            distance += 1
            routes[s] = (distance, cost, cycle)

    def finish(self, route, count):
        distance, lead, (prefix, powers, products) = route
        turns, rest = divmod(count - distance, len(prefix))
        state, tail = prefix[rest]
        join = self.join
        if not turns:
            if not distance:
                return prefix[rest]
            return state, join(lead, tail) if rest else lead

        if turns in products:
            total = products[turns]
        else:
            level = turns.bit_length() - 1
            while len(powers) <= level:
                powers.append(join(powers[-1], powers[-1]))
            total = powers[level]
            bits = turns - (1 << level)
            while bits:
                level = bits.bit_length() - 1
                total = join(total, powers[level])
                bits -= 1 << level
            if len(products) >= 16:
                products.clear()
            products[turns] = total
        if distance:
            total = join(lead, total)
        if rest:
            total = join(total, tail)
        return state, total

    def run(self, state, count):
        route = self.routes.get(state)
        if route is None and count > 8:
            self.discover(state, count)
            route = self.routes.get(state)
        if route is not None and count >= route[0]:
            return self.finish(route, count)

        # Short requests, or requests ending before the cycle entry.
        steps, join = self.steps, self.join
        total = self.zero
        for j in range(count):
            edge = steps.get(state)
            if edge is None:
                steps[state] = edge = self.scan(self.item, self.index, state)
            state, value = edge
            total = join(total, value) if j else value
        return state, total


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.width = width
        self.blocks = (len(items) + width - 1) // width
        self.scan, self.join, self.zero = scan, join, identity
        self.stateless = states == 1
        self.clear()

    def clear(self):
        self.runs = {}
        self.recent = {}
        self.whole = None
        self.levels = []
        self.dirty = set()
        self.partial = {}
        self.halves = {}
        self.edges = {}
        self.remaining = 4 * self.width

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        atom = self.runs.get(index)
        if atom is None:
            if len(self.runs) >= 128:
                self.runs.clear()
            self.runs[index] = atom = _Repeater(self, index)
        if count == 1:
            answer = atom.steps.get(state)
            if answer is None:
                atom.steps[state] = answer = self.scan(atom.item, index, state)
            return answer
        key = state, count
        answer = atom.answers.get(key)
        if answer is None:
            answer = atom.run(state, count)
            if len(atom.answers) >= 128:
                atom.answers.clear()
            atom.answers[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, dirty = self.data, self.dirty
        changed = False
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            changed = True
            if self.runs:
                self.runs.pop(i, None)
            if self.stateless:
                block = i // self.width
                dirty.add(block)
                if self.partial:
                    self.partial.pop(block, None)
        if changed:
            self.recent.clear()
            self.whole = None
            self.halves.clear()
            self.edges.clear()
            self.remaining = 4 * self.width

    def _leaf(self, i):
        if self.levels:
            return self.levels[0][i]
        if i not in self.partial:
            lo = i * self.width
            self.partial[i] = self.scan(tuple(self.data[lo:lo + self.width]), lo, 0)[1]
        return self.partial[i]

    def _prepare(self):
        """Build or repair shared stateless leaves when first needed."""
        width, data, scan = self.width, self.data, self.scan
        levels, dirty = self.levels, self.dirty
        if not levels and self.partial:
            levels.append([self._leaf(i) for i in range(self.blocks)])
            self.partial.clear()
        elif not levels:
            levels.append([scan(tuple(data[i:i + width]), i, 0)[1]
                           for i in range(0, self.n, width)])
        elif dirty:
            # A failed callback must not leave a half-repaired tree installed.
            self.levels = []
            below = levels[0]
            parents = set()
            for i in dirty:
                lo = i * width
                value = scan(tuple(data[lo:lo + width]), lo, 0)[1]
                if below[i] is not value:
                    below[i] = value
                    parents.add(i >> 1)
            join = self.join
            for row in levels[1:]:
                if not parents:
                    break
                changed = set()
                for i in parents:
                    j = i << 1
                    value = below[j]
                    if j + 1 < len(below):
                        value = join(value, below[j + 1])
                    if row[i] is not value:
                        row[i] = value
                        changed.add(i >> 1)
                parents, below = changed, row
            self.levels = levels
        dirty.clear()

    def _full(self):
        if self.blocks <= 1 or 2 * len(self.dirty) >= self.blocks:
            self.levels.clear()
            self.dirty.clear()
            return self.scan(tuple(self.data), 0, 0)
        if not self.levels and not self.dirty and not self.partial:
            return self.scan(tuple(self.data), 0, 0)
        self._prepare()
        # Only whole-range requests need these upper levels.
        join = self.join
        row = self.levels[-1]
        while len(row) > 1:
            above = [join(row[i], row[i + 1]) for i in range(0, len(row) - 1, 2)]
            if len(row) & 1:
                above.append(row[-1])
            self.levels.append(above)
            row = above
        return 0, row[0]

    def _range(self, lo, hi):
        # Disjoint sparse table. Each half grows outward only as requested.
        w = self.width
        first, last = (lo + w - 1) // w, hi // w - 1
        if self.levels and self.dirty:
            self._prepare()
        join = self.join
        if first == last:
            total = self._leaf(first)
        else:
            level = (first ^ last).bit_length() - 1
            mid = (last >> level) << level
            pair = self.halves.get(mid)
            if pair is None:
                self.halves[mid] = pair = ([self._leaf(mid - 1)], [self._leaf(mid)])
            left, right = pair
            a, b = mid - first, last - mid + 1
            while len(left) < a:
                left.append(join(self._leaf(mid - len(left) - 1), left[-1]))
            while len(right) < b:
                right.append(join(right[-1], self._leaf(mid + len(right))))
            total = join(left[a - 1], right[b - 1])

        # Each ragged left or right edge is determined by one endpoint.
        end, edges = (last + 1) * w, self.edges
        if len(edges) >= 1024:
            edges.clear()
        if lo < first * w:
            if lo not in edges:
                edges[lo] = self.scan(tuple(self.data[lo:first * w]), lo, 0)[1]
            total = join(edges[lo], total)
        if end < hi:
            if -hi not in edges:
                edges[-hi] = self.scan(tuple(self.data[end:hi]), end, 0)[1]
            total = join(total, edges[-hi])
        return 0, total

    def _state_range(self, lo, hi, state):
        # Split once. Equal endpoints across different requests can then
        # share an exact subquery, including its actual incoming state.
        level = (lo ^ (hi - 1)).bit_length() - 1
        mid = ((hi - 1) >> level) << level
        recent = self.recent
        key = lo, mid, state
        first = recent.get(key)
        if first is None:
            recent[key] = first = self.scan(tuple(self.data[lo:mid]), lo, state)
        key = mid, hi, first[0]
        second = recent.get(key)
        if second is None:
            recent[key] = second = self.scan(tuple(self.data[mid:hi]), mid, first[0])
        return second[0], self.join(first[1], second[1])

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.zero
        if self.stateless and lo == 0 and hi == self.n:
            if self.whole is None:
                self.whole = self._full()
            return self.whole

        key = lo, hi, state
        result = self.recent.get(key)
        if result is not None:
            return result
        long = hi - lo >= 2 * self.width
        if long and self.remaining <= 0:
            result = self._range(lo, hi) if self.stateless else self._state_range(lo, hi, state)
        else:
            if long:
                self.remaining -= hi - lo
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        if len(self.recent) >= 2048:
            self.recent.clear()
        self.recent[key] = result
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
