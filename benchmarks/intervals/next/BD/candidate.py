"""Ordered interval summaries and shared cycles for finite-state repetitions."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Sparse(dict):
    def __missing__(self, key):
        return None


class _Atom:
    """One fixed position. Cache one edge and one route per reached state."""

    __slots__ = ("piece", "edges", "routes", "answers")

    def __init__(self, item, states):
        self.piece = (item,)
        self.edges = [None] * states if states <= 64 else _Sparse()
        self.routes = [None] * states if states <= 64 else _Sparse()
        self.answers = {}

    def trace(self, start, count, index, scan, join, identity):
        # Stop at the requested length, a known route, or the first back edge.
        edges, routes = self.edges, self.routes
        path, seen = [], {}
        state = start
        while state not in seen and routes[state] is None and len(path) < count:
            step = edges[state]
            if step is None:
                step = edges[state] = scan(self.piece, index, state)
            seen[state] = len(path)
            path.append((state, step[1]))
            state = step[0]

        if state in seen:
            # Pick a single anchor shared by every rotation of this cycle.
            first = seen[state]
            prefix = [(state, identity)]
            product = path[first][1]
            for i in range(first + 1, len(path)):
                s, weight = path[i]
                prefix.append((s, product))
                product = join(product, weight)
            routes[state] = (0, identity, (prefix, [product], {}))
        elif routes[state] is None:
            # The request ended before we found any cycle.
            value = path[0][1]
            for i in range(1, len(path)):
                value = join(value, path[i][1])
            return state, value

        distance, lead, loop = routes[state]
        for s, weight in reversed(path):
            if s == state:
                # Crossing the anchor backwards starts the transient prefix.
                distance = 0
                continue
            lead = join(weight, lead) if distance else weight
            distance += 1
            routes[s] = (distance, lead, loop)
        return None


def _laps(loop, count, join):
    # Every factor is a power of the SAME ordered cycle product.
    _, powers, digits = loop
    # Different starting phases often need the same number of whole laps.
    if count in digits:
        return digits[count]
    bits = count.bit_length()
    while len(powers) < bits:
        powers.append(join(powers[-1], powers[-1]))
    if not count & (count - 1):
        return powers[bits - 1]
    laps, shift = count, 0
    have = False
    while count:
        digit = count & 15
        if digit:
            key = digit << shift
            if key in digits:
                part = digits[key]
            else:
                # Use only the powers in this nonzero hexadecimal digit.
                bit = key.bit_length() - 1
                part = powers[bit]
                rest = key ^ (1 << bit)
                while rest:
                    bit = rest.bit_length() - 1
                    part = join(part, powers[bit])
                    rest ^= 1 << bit
                digits[key] = part
            value = join(value, part) if have else part
            have = True
        count >>= 4
        shift += 4
    if len(digits) < 256:
        digits[laps] = value
    return value


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (self.n + width - 1) // width
        self.atom_limit = max(1, min(128, 4096 // states))
        self.clear()

    def clear(self):
        self.atoms = {}
        self._forget_ranges()

    def _forget_ranges(self):
        self.recent = {}
        self.whole = None
        self.levels = []
        self.dirty = set()
        self.arms = {}
        self.transitions = {}
        self.admit = False

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) >= self.atom_limit:
                self.atoms.pop(next(iter(self.atoms)))
            atom = self.atoms[index] = _Atom(self.data[index], self.states)
        if count == 1:
            step = atom.edges[state]
            if step is None:
                step = atom.edges[state] = self.scan(atom.piece, index, state)
            return step

        key = state, count
        answer = atom.answers.get(key)
        if answer is not None:
            return answer
        join = self.join
        route = atom.routes[state]
        if route is None:
            answer = atom.trace(state, count, index, self.scan, join, self.identity)
            route = atom.routes[state]
        if answer is None:
            distance, lead, loop = route
            if count < distance:
                # Stop inside a previously traced path. No inverse is assumed.
                end, value = atom.edges[state]
                for _ in range(count - 1):
                    end, weight = atom.edges[end]
                    value = join(value, weight)
            else:
                laps, tail = divmod(count - distance, len(loop[0]))
                end, value = loop[0][tail]
                if laps:
                    full = _laps(loop, laps, join)
                    value = join(full, value) if tail else full
                if distance:
                    value = join(lead, value) if laps or tail else lead
            answer = end, value
        if len(atom.answers) == 128:
            atom.answers.clear()
        atom.answers[key] = answer
        return answer

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.states == 1 and lo == 0 and hi == self.n:
            if self.whole is None:
                if self.dirty:
                    self.whole = self._root()
                else:
                    self.whole = self.scan(tuple(self.data), 0, 0)
            return self.whole

        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        indexable = self.states <= 16 and hi - lo >= 3 * self.width
        if indexable and self.admit:
            answer = self._range(lo, hi, state)
        else:
            if indexable:
                self.admit = True
            answer = self.scan(tuple(self.data[lo:hi]), lo, state)
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def _range(self, lo, hi, state):
        # The high differing bit chooses one midpoint. Cache outward
        # products from there so any full-block interior uses two values.
        width = self.width
        first = (lo + width - 1) // width
        last = hi // width - 1
        half = 1 << ((first ^ last).bit_length() - 1)
        mid = (first & -half) + half
        if self.states > 1:
            return self._stateful(lo, hi, state, first, mid, last)
        arms = self.arms.get(mid)
        if arms is None:
            arms = self.arms[mid] = ([], [])
        left, right = arms
        if not self.levels:
            self.levels.append([None] * self.blocks)
        leaves = self.levels[0]
        scan, join, data = self.scan, self.join, self.data
        a, b = mid - first - 1, last - mid
        if len(left) <= a:
            for i in range(mid - len(left) - 1, first - 1, -1):
                pair = leaves[i]
                if pair is None:
                    offset = i * width
                    pair = leaves[i] = scan(tuple(data[offset:offset + width]), offset, 0)
                left.append(join(pair[1], left[-1]) if left else pair[1])
        if len(right) <= b:
            for i in range(mid + len(right), last + 1):
                pair = leaves[i]
                if pair is None:
                    offset = i * width
                    pair = leaves[i] = scan(tuple(data[offset:offset + width]), offset, 0)
                right.append(join(right[-1], pair[1]) if right else pair[1])
        value = join(left[a], right[b])
        if lo != first * width:
            value = join(scan(tuple(data[lo:first * width]), lo, 0)[1], value)
        stop = (last + 1) * width
        if stop != hi:
            value = join(value, scan(tuple(data[stop:hi]), stop, 0)[1])
        return 0, value

    def _block(self, key):
        pair = self.transitions.get(key)
        if pair is None:
            i, state = key
            lo = i * self.width
            piece = tuple(self.data[lo:lo + self.width])
            pair = self.transitions[key] = self.scan(piece, lo, state)
        return pair

    def _stateful(self, lo, hi, state, first, mid, last):
        # Only reached incoming states acquire entries. Discover left suffixes
        # in forward order, then save their products on the way back.
        start, stop = first * self.width, (last + 1) * self.width
        join = self.join
        if lo < start:
            state, prefix = self.scan(tuple(self.data[lo:start]), lo, state)
        arms = self.arms.get(mid)
        if arms is None:
            arms = self.arms[mid] = ({}, {})
        left, right = arms
        path = []
        for i in range(first, mid):
            key = i, state
            suffix = left.get(key)
            if suffix is not None:
                state = suffix[0]
                break
            state, value = self._block(key)
            path.append((key, value))
        for key, value in reversed(path):
            if suffix is not None:
                value = join(value, suffix[1])
            suffix = left[key] = state, value

        # A right prefix is keyed by its incoming state at the midpoint.
        chain = right.get(state)
        if chain is None:
            chain = right[state] = []
        for i in range(mid + len(chain), last + 1):
            if chain:
                end, value = self._block((i, chain[-1][0]))
                chain.append((end, join(chain[-1][1], value)))
            else:
                chain.append(self._block((i, state)))
        state, value = chain[last - mid]
        value = join(suffix[1], value)
        if lo < start:
            value = join(prefix, value)
        if stop < hi:
            state, weight = self.scan(tuple(self.data[stop:hi]), stop, state)
            value = join(value, weight)
        return state, value

    def _root(self):
        # Whole-input reads after sparse edits maintain a compact reduction
        # tree over the same leaves, with no recursive descent on a hit.
        levels, dirty = self.levels, self.dirty
        width, data, join = self.width, self.data, self.join
        if not levels:
            levels.append([None] * self.blocks)
        leaves = levels[0]
        build = len(levels) == 1
        for i in range(self.blocks) if build else dirty:
            if leaves[i] is None:
                start = i * width
                leaves[i] = self.scan(tuple(data[start:start + width]), start, 0)
        children = leaves
        if build:
            while len(children) > 1:
                parents = [(0, join(children[i][1], children[i + 1][1]))
                           for i in range(0, len(children) - 1, 2)]
                if len(children) % 2:
                    parents.append(children[-1])
                levels.append(parents)
                children = parents
        else:
            for parents in levels[1:]:
                dirty = {i >> 1 for i in dirty}
                for i in dirty:
                    j = i * 2
                    left = children[j]
                    if j + 1 < len(children):
                        parents[i] = 0, join(left[1], children[j + 1][1])
                    else:
                        parents[i] = left
                children = parents
        self.dirty.clear()
        return children[0]

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, atoms, width = self.data, self.atoms, self.width
        touched = set()
        changed = False
        for pos, item in edits:
            if data[pos] is item:
                continue
            changed = True
            data[pos] = item
            if atoms:
                atoms.pop(pos, None)
            if self.states == 1:
                touched.add(pos // width)
        if not changed:
            return
        self.dirty.update(touched)
        if self.states > 1 or 2 * len(self.dirty) >= self.blocks:
            self._forget_ranges()
            return
        self.whole = None
        self.recent.clear()
        if self.levels:
            leaves = self.levels[0]
            for i in touched:
                leaves[i] = None
        if self.arms:
            if len(touched) * self.blocks.bit_length() >= self.blocks:
                self.arms.clear()
                self.admit = False
                return
            # At each scale only one midpoint can have extended an arm
            # through this block. Retain its shorter, unaffected prefixes.
            for i in touched:
                half = 1
                while half < self.blocks:
                    mid = (i & -(2 * half)) + half
                    arms = self.arms.get(mid)
                    if arms is not None:
                        if i < mid:
                            del arms[0][mid - i - 1:]
                        else:
                            del arms[1][i - mid:]
                    half <<= 1
