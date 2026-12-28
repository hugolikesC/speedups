"""Ordered interval reductions with reusable cuts and finite-state return paths."""


class _Atom:
    """One position. A route ends at a chosen anchor on a cycle."""

    def __init__(self, index, item, scan, join, identity):
        self.index = index
        self.piece = (item,)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.edges = {}
        self.routes = {}
        self.jumps = {}
        self.answers = {}

    def step(self, s):
        edge = self.edges.get(s)
        if edge is None:
            edge = self.edges[s] = self.scan(self.piece, self.index, s)
        return edge

    def _discover(self, s):
        # At most one new cycle, or the walk merges into an old route.
        path = {}
        while s not in self.routes and s not in path:
            path[s] = len(path)
            s = self.step(s)[0]
        if s not in self.routes:
            ring = list(path)[path[s]:]
            prefixes = [(s, self.identity)]
            for u in ring:
                nxt, edge = self.edges[u]
                acc = edge if len(prefixes) == 1 else self.join(prefixes[-1][1], edge)
                prefixes.append((nxt, acc))
            self.routes[s] = (0, self.identity, prefixes, [prefixes[-1][1]])
            del path[s]

        # Reverse order first covers the rest of a new ring, then its stem.
        for u in reversed(path):
            nxt, edge = self.edges[u]
            distance, head, prefixes, powers = self.routes[nxt]
            value = self.join(edge, head) if distance else edge
            self.routes[u] = distance + 1, value, prefixes, powers

    def _jump(self, s, level):
        if not level:
            return self.step(s)
        key = s, level
        pair = self.jumps.get(key)
        if pair is None:
            mid, a = self._jump(s, level - 1)
            end, b = self._jump(mid, level - 1)
            pair = self.jumps[key] = end, self.join(a, b)
        return pair

    def run(self, s, n, states):
        route = self.routes.get(s)
        if route is None and n >= states:
            self._discover(s)
            route = self.routes[s]
        if route is None or n < route[0]:
            # Short calls need not pay to discover the entire orbit.
            level = n.bit_length() - 1
            s, result = self._jump(s, level)
            n -= 1 << level
            while n:
                level = n.bit_length() - 1
                s, part = self._jump(s, level)
                result = self.join(result, part)
                n -= 1 << level
            return s, result

        distance, result, prefix, powers = route
        loops, tail = divmod(n - distance, len(prefix) - 1)
        if not distance and not loops:
            return prefix[tail]
        if loops:
            level = loops.bit_length() - 1
            while len(powers) <= level:
                powers.append(self.join(powers[-1], powers[-1]))
            result = self.join(result, powers[level]) if distance else powers[level]
            loops -= 1 << level
            while loops:
                level = loops.bit_length() - 1
                result = self.join(result, powers[level])
                loops -= 1 << level
        end, last = prefix[tail]
        if tail:
            result = self.join(result, last)
        return end, result


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.mutable = False
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.n = len(items)
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << (max(1, self.blocks) - 1).bit_length()
        self.clear()

    def clear(self):
        self.atoms = {}
        self.recent = {}
        self.tree = None
        self.cuts = {}
        self.defer = False
        self.patch = self.flanks = None
        self.reused = False

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) == 64:
                self.atoms.clear()
            atom = self.atoms[index] = _Atom(index, self.items[index], self.scan,
                                              self.join, self.identity)
        if count == 1:
            return atom.step(state)
        key = state, count
        pair = atom.answers.get(key)
        if pair is None:
            pair = atom.run(state, count, self.states)
            if len(atom.answers) == 256:
                atom.answers.clear()
            atom.answers[key] = pair
        return pair

    def _scan(self, lo, hi, s):
        return self.scan(tuple(self.items[lo:hi]), lo, s)

    def _node(self, node, start, span, s):
        # All coordinates here except node are in blocks.
        slot = self.tree[node]
        if slot is not None:
            if self.states == 1:
                return slot
            hit = slot.get(s)
            if hit is not None:
                return hit
        if span == 1:
            pair = self._scan(start * self.width, (start + 1) * self.width, s)
        else:
            half = span >> 1
            pair = self._node(node * 2, start, half, s)
            if start + half < self.blocks:
                end, b = self._node(node * 2 + 1, start + half, half, pair[0])
                pair = end, self.join(pair[1], b)
        if self.states == 1:
            self.tree[node] = pair
        elif slot is None or len(slot) == 8:
            self.tree[node] = {s: pair}
        else:
            slot[s] = pair
        return pair

    def _cut(self, first, last):
        # Inclusive block ends. Their highest differing bit identifies a cut.
        if first == last:
            return self._node(self.base + first, first, 1, 0)[1]
        level = (first ^ last).bit_length() - 1
        mid = (last >> level) << level
        sides = self.cuts.get(mid)
        if sides is None:
            sides = self.cuts[mid] = ([], [])
        left, right = sides
        while len(left) < mid - first:
            i = mid - 1 - len(left)
            v = self._node(self.base + i, i, 1, 0)[1]
            left.append(self.join(v, left[-1]) if left else v)
        while len(right) <= last - mid:
            i = mid + len(right)
            v = self._node(self.base + i, i, 1, 0)[1]
            right.append(self.join(right[-1], v) if right else v)
        return self.join(left[mid - first - 1], right[last - mid])

    def _range(self, lo, hi, s):
        width = self.width
        first = (lo + width - 1) // width
        stop = self.blocks if hi == self.n else hi // width
        have = lo != first * width
        if have:
            s, result = self._scan(lo, first * width, s)
        if self.cuts is not None:
            v = self._cut(first, stop - 1)
            result = self.join(result, v) if have else v
        else:
            while first < stop:
                span = 1 << ((stop - first).bit_length() - 1)
                if first:
                    span = min(span, first & -first)
                s, v = self._node((self.base + first) // span, first, span, s)
                result = self.join(result, v) if have else v
                have = True
                first += span
        if stop * width < hi:
            s, v = self._scan(stop * width, hi, s)
            result = self.join(result, v)
        return s, result

    def _patched(self):
        # A single possible state makes both surroundings reusable independently.
        lo, hi = self.patch
        if self.flanks is None:
            self.flanks = self.query(0, lo), self.query(hi, self.n)
        before, after = self.flanks
        _, value = self._scan(lo, hi, 0)
        if lo:
            value = self.join(before[1], value)
        if hi < self.n:
            value = self.join(value, after[1])
        return 0, value

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        if length == self.n and self.reused:
            pair = self._patched()
        elif length < 2 * self.width or self.defer:
            pair = self._scan(lo, hi, state)
            self.defer = False
        else:
            if self.tree is None:
                self.tree = [None] * (2 * self.base)
                if self.states != 1:
                    self.cuts = None
            if length == self.n:
                pair = self._node(1, 0, self.base, state)
            else:
                pair = self._range(lo, hi, state)
        if len(self.recent) == 512:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if not self.mutable:
            self.items = list(self.items)
            self.mutable = True
        dirty = set()
        for index, value in edits:
            if self.items[index] is not value:
                self.items[index] = value
                self.atoms.pop(index, None)
                dirty.add(index // self.width)
        if not dirty:
            return
        self.recent.clear()
        self.cuts = None
        patch = None
        if self.states == 1 and len(dirty) == 1 and self.blocks > 2:
            if len(edits) == 1:
                patch = index, index + 1
            else:
                start = next(iter(dirty)) * self.width
                patch = start, min(self.n, start + self.width)
        self.reused = patch is not None and patch == self.patch
        if not self.reused:
            self.flanks = None
        self.patch = patch
        if len(dirty) * 2 >= self.blocks:
            self.tree = None
            self.defer = True
        elif self.tree is not None:
            for i in dirty:
                node = self.base + i
                while node and self.tree[node] is not None:
                    self.tree[node] = None
                    node >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
