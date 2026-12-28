"""Ordered interval reductions and per-position finite-state orbits."""


class _Cycle:
    __slots__ = ("prefix", "squares", "recent")

    def __init__(self, anchor, steps, identity, join):
        # One orientation per cycle. Every full lap begins at the anchor.
        self.prefix = [(anchor, identity)]
        q, value = steps[anchor]
        while q != anchor:
            self.prefix.append((q, value))
            q, part = steps[q]
            value = join(value, part)
        self.squares = [value]
        self.recent = {}

    def laps(self, turns, join):
        powers = self.squares
        if turns == 1:
            return powers[0]
        if turns in self.recent:
            return self.recent[turns]
        bit = turns.bit_length() - 1
        while len(powers) <= bit:
            powers.append(join(powers[-1], powers[-1]))
        value = powers[bit]
        rest = turns ^ (1 << bit)
        while rest:
            bit = rest.bit_length() - 1
            value = join(value, powers[bit])
            rest ^= 1 << bit
        if len(self.recent) == 16:
            self.recent.clear()
        self.recent[turns] = value
        return value


def _attach(path, target, routes, steps, join):
    distance, value, cycle = routes[target]
    for q in reversed(path):
        part = steps[q][1]
        value = join(part, value) if distance else part
        distance += 1
        routes[q] = distance, value, cycle


def _learn(q, routes, steps, item, index, scan, join, identity):
    # Follow only unclassified states. Stop at an old component or a loop.
    seen, path = {}, []
    while q not in routes and q not in seen:
        seen[q] = len(path)
        path.append(q)
        step = steps.get(q)
        if step is None:
            steps[q] = step = scan(item, index, q)
        q = step[0]
    if q in seen:
        cycle = _Cycle(q, steps, identity, join)
        routes[q] = 0, identity, cycle
        # Another entry point can stop at q later. Do not construct all
        # rotated suffixes just to serve a single cold request.
        del path[seen[q]:]
    _attach(path, q, routes, steps, join)


def _finish(route, count, join):
    distance, value, cycle = route
    turns, tail = divmod(count - distance, len(cycle.prefix))
    if turns:
        full = cycle.laps(turns, join)
        value = join(value, full) if distance else full
    state, suffix = cycle.prefix[tail]
    if tail:
        value = join(value, suffix) if distance or turns else suffix
    return state, value


class _Atom:
    """Short powers and long routes share all one-step scans at this offset."""

    __slots__ = ("piece", "index", "levels", "routes")

    def __init__(self, item, index):
        self.piece = (item,)
        self.index = index
        self.levels = [{}]
        self.routes = {}

    def power(self, level, state, scan, join):
        row = self.levels[level]
        found = row.get(state)
        if found is not None:
            return found
        if level:
            q, left = self.power(level - 1, state, scan, join)
            end, right = self.power(level - 1, q, scan, join)
            answer = end, join(left, right)
        else:
            answer = scan(self.piece, self.index, state)
        row[state] = answer
        return answer

    def run(self, state, count, scan, join, identity, states):
        if count > states:
            if state not in self.routes:
                _learn(state, self.routes, self.levels[0], self.piece,
                       self.index, scan, join, identity)
            return _finish(self.routes[state], count, join)
        route = self.routes.get(state)
        if route is not None and route[0] <= count:
            return _finish(route, count, join)
        level = count.bit_length() - 1
        while len(self.levels) <= level:
            self.levels.append({})
        answer = self.power(level, state, scan, join)
        count ^= 1 << level
        while count:
            level = count.bit_length() - 1
            q, right = self.power(level, answer[0], scan, join)
            answer = q, join(answer[1], right)
            count ^= 1 << level
        return answer


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << max(0, self.blocks - 1).bit_length()
        self.limit = max(4096, states * 4)
        self.clear()

    def clear(self):
        self.nodes = {}
        self.ranges = {}
        self.volume = 0
        self.atoms = {}
        self.steps = 0
        self.runs = {}

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = index, count, state
        result = self.runs.get(key)
        if result is not None:
            return result
        atom = self.atoms.get(index)
        if atom is None and count == 1:
            result = self.scan((self.data[index],), index, state)
        else:
            if atom is None:
                self.atoms[index] = atom = _Atom(self.data[index], index)
            before = len(atom.levels[0])
            result = atom.run(state, count, self.scan, self.join, self.identity, self.states)
            self.steps += len(atom.levels[0]) - before
            if self.steps > self.limit:
                self.atoms = {index: atom}
                self.steps = len(atom.levels[0])
        if len(self.runs) == 2048:
            self.runs.clear()
        self.runs[key] = result
        return result

    def _span(self, node, state, probe=True):
        cached = self.nodes.get(node)
        if cached is not None:
            if self.states == 1:
                return cached
            if cached[0] == state:
                return cached[1]

        # On conflict, probe along the left spine. Right siblings cost at
        # most one scan each if the state still has not converged.
        size = self.base >> (node.bit_length() - 1)
        lo = (node * size - self.base) * self.width
        if size == 1 or (cached is not None and not probe):
            answer = self.scan(tuple(self.data[lo:lo + size * self.width]), lo, state)
        else:
            answer = self._span(2 * node, state)
            if lo + (size // 2) * self.width < self.n:
                end, right = self._span(2 * node + 1, answer[0], cached is None)
                answer = end, self.join(answer[1], right)
        self.nodes[node] = answer if self.states == 1 else (state, answer)
        return answer

    def _indexed(self, lo, hi, state):
        if lo == 0 and hi == self.n:
            return self._span(1, state)
        width = self.width
        leaf = (lo + width - 1) // width
        stop = hi // width
        acc = None
        if lo < leaf * width:
            acc = self.scan(tuple(self.data[lo:leaf * width]), lo, state)
            state = acc[0]
        while leaf < stop:
            size = 1 << ((stop - leaf).bit_length() - 1)
            if leaf:
                size = min(size, leaf & -leaf)
            part = self._span((self.base + leaf) // size, state)
            state = part[0]
            acc = part if acc is None else (state, self.join(acc[1], part[1]))
            leaf += size
        if stop * width < hi:
            part = self.scan(tuple(self.data[stop * width:hi]), stop * width, state)
            acc = part if acc is None else (part[0], self.join(acc[1], part[1]))
        return acc

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        answer = self.ranges.get(key)
        if answer is not None:
            return answer
        length = hi - lo
        if length < 2 * self.width or self.volume < self.n:
            answer = self.scan(tuple(self.data[lo:hi]), lo, state)
            if length >= 2 * self.width:
                self.volume += length
        else:
            answer = self._indexed(lo, hi, state)
        if len(self.ranges) == 1024:
            self.ranges.clear()
        self.ranges[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        touched = set()
        for i, value in edits:
            if self.data[i] is value:
                continue
            self.data[i] = value
            touched.add(i // self.width)
            if self.atoms:
                atom = self.atoms.pop(i, None)
                if atom is not None:
                    self.steps -= len(atom.levels[0])
        if not touched:
            return
        self.ranges.clear()
        self.runs.clear()
        if 2 * len(touched) >= self.blocks:
            self.nodes.clear()
            self.volume = 0
        elif self.nodes:
            for block in touched:
                node = self.base + block
                while node and self.nodes.pop(node, None) is not None:
                    node //= 2


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
