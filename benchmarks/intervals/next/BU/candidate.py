"""Lazy interval summaries and shared cycle decompositions for repeated items."""


class _Cycle:
    __slots__ = "prefix", "words", "group", "product"

    def __init__(self, ring, steps, join, identity):
        # prefix[r] gives the state and ordered contribution after r steps
        # from the chosen anchor. One full lap returns to that anchor.
        prefix = [(ring[0], identity)]
        state, total = steps[ring[0]]
        for vertex in ring[1:]:
            prefix.append((state, total))
            state, part = steps[vertex]
            total = join(total, part)
        self.prefix = prefix
        self.words = {1: total}
        self.group = 0
        self.product = identity

    def laps(self, n, join):
        # Adjacent starting phases often need the same upper digits.
        if n < 16:
            return self._compose(n, join)
        group = n & ~15
        if self.group != group:
            self.product = self._compose(group, join)
            self.group = group
        if n == group:
            return self.product
        return join(self.product, self._compose(n - group, join))

    def _compose(self, n, join):
        # Cache only nonzero, aligned hexadecimal digits of the lap count.
        # Values can be arbitrary opaque objects, including None.
        words = self.words
        if n in words:
            return words[n]
        shift = (n.bit_length() - 1) & ~3
        head = (n >> shift) << shift
        if head != n:
            return join(self._compose(head, join), self._compose(n - head, join))
        bit = n & -n
        if n == bit:
            half = self._compose(n >> 1, join)
            value = join(half, half)
        else:
            value = join(self._compose(n - bit, join), self._compose(bit, join))
        words[n] = value
        return value


class _Atom:
    __slots__ = "piece", "offset", "jumps", "routes", "recent"

    def __init__(self, item, offset):
        self.piece = (item,)
        self.offset = offset
        self.jumps = [{}]
        self.routes = {}
        self.recent = {}

    def _discover(self, state, scan, join, identity):
        # Walk until a known route or a new cycle. A route ends at a
        # shared cycle anchor, even when the route begins on the cycle.
        path, seen = [], {}
        routes, steps = self.routes, self.jumps[0]
        while state not in routes and state not in seen:
            seen[state] = len(path)
            path.append(state)
            if state not in steps:
                steps[state] = scan(self.piece, self.offset, state)
            state = steps[state][0]
        if state in routes:
            depth, suffix, cycle = routes[state]
        else:
            cycle = _Cycle(path[seen[state]:], steps, join, identity)
            depth, suffix = 0, identity
        for vertex in reversed(path):
            if vertex == state:
                depth, suffix = 0, identity
            else:
                part = steps[vertex][1]
                suffix = join(part, suffix) if depth else part
                depth += 1
            routes[vertex] = depth, suffix, cycle

    def _jump(self, level, state, scan, join):
        row = self.jumps[level]
        pair = row.get(state)
        if pair is None:
            if level:
                mid, left = self._jump(level - 1, state, scan, join)
                end, right = self._jump(level - 1, mid, scan, join)
                pair = end, join(left, right)
            else:
                pair = scan(self.piece, self.offset, state)
            row[state] = pair
        return pair

    def run(self, n, state, engine):
        scan, join = engine.scan, engine.join
        route = self.routes.get(state)
        if route is None and n >= engine.states:
            self._discover(state, scan, join, engine.identity)
            route = self.routes[state]
        if route is not None and n >= route[0]:
            depth, total, cycle = route
            copies, rest = divmod(n - depth, len(cycle.prefix))
            end, tail = cycle.prefix[rest]
            if copies:
                laps = cycle.laps(copies, join)
                total = join(total, laps) if depth else laps
            if rest:
                total = join(total, tail) if depth or copies else tail
            result = end, total
        else:
            # Short requests need only the reached powers, not a full orbit.
            level = n.bit_length() - 1
            while len(self.jumps) <= level:
                self.jumps.append({})
            result = self._jump(level, state, scan, join)
            n -= 1 << level
            while n:
                level = n.bit_length() - 1
                end, part = self._jump(level, result[0], scan, join)
                result = end, join(result[1], part)
                n -= 1 << level
        return result


class _Engine:
    __slots__ = ("data", "scan", "join", "identity", "width", "states",
                 "blocks", "size", "tree", "ready", "answers", "atoms")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (len(items) + width - 1) // width
        self.size = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.tree = None
        self.ready = False
        self.answers = {}
        self.atoms = {}

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        atoms = self.atoms
        atom = atoms.get(index)
        if atom is None:
            if len(atoms) >= 128:
                del atoms[next(iter(atoms))]
            atoms[index] = atom = _Atom(self.data[index], index)
        if count == 1:
            steps = atom.jumps[0]
            pair = steps.get(state)
            if pair is None:
                steps[state] = pair = self.scan(atom.piece, index, state)
            return pair
        key = state, count
        pair = atom.recent.get(key)
        if pair is None:
            pair = atom.run(count, state, self)
            if len(atom.recent) >= 512:
                atom.recent.clear()
            atom.recent[key] = pair
        return pair

    def _raw(self, lo, hi, state):
        part = self.data[lo:hi]
        return self.scan(part if type(part) is tuple else tuple(part), lo, state)

    def _node(self, i, lo, span, state):
        slot = self.tree[i]
        if slot is not None:
            if self.states == 1:
                return slot
            hit = slot.get(state)
            if hit is not None:
                return hit
        if span == self.width:
            answer = self._raw(lo, lo + span, state)
        else:
            half = span >> 1
            answer = self._node(2 * i, lo, half, state)
            if lo + half < len(self.data):
                end, value = self._node(2 * i + 1, lo + half, half, answer[0])
                answer = end, self.join(answer[1], value)
        if self.states == 1:
            self.tree[i] = answer
        elif slot is None:
            self.tree[i] = {state: answer}
        else:
            slot[state] = answer
        return answer

    def _range(self, lo, hi, state):
        width = self.width
        if lo == 0 and hi == len(self.data):
            return self._node(1, 0, self.size * width, state)
        start = (lo + width - 1) // width
        stop = hi // width
        result = None
        if lo < start * width:
            result = self._raw(lo, start * width, state)
            state = result[0]
        while start < stop:
            count = 1 << ((stop - start).bit_length() - 1)
            if start:
                count = min(count, start & -start)
            i = (self.size + start) // count
            pair = self._node(i, start * width, count * width, state)
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
            start += count
        if stop * width < hi:
            end, part = self._raw(stop * width, hi, state)
            result = end, self.join(result[1], part)
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        result = self.answers.get(key)
        if result is not None:
            return result
        if hi - lo < 2 * self.width:
            result = self._raw(lo, hi, state)
        elif not self.ready:
            result = self._raw(lo, hi, state)
            self.ready = True
        else:
            if self.tree is None:
                self.tree = [None] * (2 * self.size)
            result = self._range(lo, hi, state)
        if len(self.answers) >= 256:
            self.answers.clear()
        self.answers[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            self.data = data = list(data)
        dirty = set()
        atoms = self.atoms
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            dirty.add(i // self.width)
            if atoms:
                atoms.pop(i, None)
        if not dirty:
            return
        self.answers.clear()
        if 2 * len(dirty) >= self.blocks:
            self.tree = None
            self.ready = False
        elif self.tree is not None:
            tree = self.tree
            for block in dirty:
                i = self.size + block
                while i and tree[i] is not None:
                    tree[i] = None
                    i >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
