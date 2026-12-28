"""Demand-driven interval folds and finite-state repetitions."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Intervals(items, scan, join, identity, width, states)


class _Intervals:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan, self.join, self.identity = scan, join, identity
        self.width = width
        self.blocks = (len(items) + width - 1) // width
        self.stateless = states == 1
        self.clear()

    def clear(self):
        self.answers = {}
        self.atoms = {}
        self.index = None
        self.edited = False
        self.volume = 0
        self.low, self.high = len(self.data), 0

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        found = self.answers.get(key)
        if found is not None:
            return found
        if self.stateless and hi - lo >= 2 * self.width:
            if self.index is None:
                self._admit(lo, hi)
            if self.index is not None:
                answer = 0, self._indexed(lo, hi)
            else:
                answer = self.scan(tuple(self.data[lo:hi]), lo, 0)
        else:
            answer = self.scan(tuple(self.data[lo:hi]), lo, state)
        if len(self.answers) >= 256:
            self.answers.clear()
        self.answers[key] = answer
        return answer

    def _admit(self, lo, hi):
        # Only long, uncached requests pay toward building an index.
        self.volume += hi - lo
        if self.edited:
            if 2 * self.volume > 3 * len(self.data):
                self.index = _Tree(self.data, self.width, self.scan,
                                   self.join, self.identity)
        else:
            self.low = min(self.low, lo)
            self.high = max(self.high, hi)
            if 2 * self.volume > 3 * (self.high - self.low):
                self.index = _Midpoints(max(1, self.width // 2))

    def _indexed(self, lo, hi):
        index, data, scan, join = self.index, self.data, self.scan, self.join
        if self.edited:
            if index.dirty:
                index.refresh(data, scan, join)
            if lo == 0 and hi == len(data):
                return index.nodes[1]
        w = index.width
        first, end = (lo + w - 1) // w, hi // w
        if self.edited:
            value = index.fold(first, end, join, self.identity)
        else:
            value = index.fold(first, end, data, scan, join)
        if lo < first * w:
            value = join(scan(tuple(data[lo:first * w]), lo, 0)[1], value)
        if end * w < hi:
            value = join(value, scan(tuple(data[end * w:hi]), end * w, 0)[1])
        return value

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, atoms, w = self.data, self.atoms, self.width
        tree = self.index if self.edited else None
        dirty = tree.dirty if tree is not None else None
        changed = False
        for i, value in edits:
            if data[i] is value:
                continue
            changed = True
            data[i] = value
            if atoms:
                atoms.pop(i, None)
            if dirty is not None:
                block = i // w
                dirty[block] = i if dirty.get(block, i) == i else -1
        if not changed:
            return
        self.answers.clear()
        self.edited = True
        self.index = tree
        # Many distinct changed leaves defeat sparse repair. Before admission
        # use the edit count as a cheap upper bound to avoid building a set.
        touched = len(tree.dirty) if tree is not None else len(edits)
        if 2 * touched >= self.blocks:
            self.index = None
            self.volume = 0

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) >= 128:
                self.atoms.clear()
            atom = self.atoms[index] = _Atom(index, (self.data[index],))
        if count == 1:
            return atom.edge(state, self.scan)
        key = state, count
        hit = atom.answers.get(key)
        if hit is not None:
            return hit
        result = atom.advance(state, count, self.scan, self.join, self.identity)
        if len(atom.answers) >= 128:
            atom.answers.clear()
        atom.answers[key] = result
        return result


class _Midpoints:
    """Extend disjoint suffix and prefix folds only to requested endpoints."""

    def __init__(self, width):
        self.width = width
        self.leaves = {}
        self.sides = {}

    def _leaf(self, i, data, scan):
        pair = self.leaves.get(i)
        if pair is None:
            start = i * self.width
            pair = self.leaves[i] = scan(tuple(data[start:start + self.width]), start, 0)
        return pair[1]

    def fold(self, first, end, data, scan, join):
        if end == first + 1:
            return self._leaf(first, data, scan)
        bit = (first ^ (end - 1)).bit_length() - 1
        mid = ((first >> bit) + 1) << bit
        sides = self.sides.get(mid)
        if sides is None:
            sides = self.sides[mid] = ([], [])
        left, right = sides
        a, b = mid - first, end - mid
        while len(left) < a:
            v = self._leaf(mid - len(left) - 1, data, scan)
            left.append(join(v, left[-1]) if left else v)
        while len(right) < b:
            v = self._leaf(mid + len(right), data, scan)
            right.append(join(right[-1], v) if right else v)
        return join(left[a - 1], right[b - 1])


class _Tree:
    """Flat balanced tree with deferred, coalesced leaf repair."""

    def __init__(self, data, width, scan, join, identity):
        self.width = width
        self.dirty = {}
        self.cuts = {}
        blocks = (len(data) + width - 1) // width
        self.base = p = 1 << (blocks - 1).bit_length()
        self.nodes = nodes = [identity] * (2 * p)
        for i, start in enumerate(range(0, len(data), width), p):
            nodes[i] = scan(tuple(data[start:start + width]), start, 0)[1]
        start, end = p, p + blocks
        while start > 1:
            for i in range(start, end - 1, 2):
                nodes[i >> 1] = join(nodes[i], nodes[i + 1])
            if end & 1:
                nodes[end >> 1] = nodes[end - 1]
            start, end = start >> 1, (end + 1) >> 1

    def _repair(self, block, pos, data, scan, join):
        # A second repair at the same isolated position pays for a split.
        # Any other edit to this block retires both saved sides.
        start = block * self.width
        end = min(len(data), start + self.width)
        if pos < 0 or end - start < 4:
            self.cuts.pop(block, None)
            return scan(tuple(data[start:end]), start, 0)[1]
        cut = self.cuts.get(block)
        if cut is None or cut[0] != pos:
            self.cuts[block] = (pos,)
            return scan(tuple(data[start:end]), start, 0)[1]
        if len(cut) == 1:
            left = scan(tuple(data[start:pos]), start, 0)[1] if pos > start else None
            right = scan(tuple(data[pos+1:end]), pos+1, 0)[1] if pos+1 < end else None
            cut = self.cuts[block] = pos, left, right
        value = scan((data[pos],), pos, 0)[1]
        if start < pos:
            value = join(cut[1], value)
        if pos + 1 < end:
            value = join(value, cut[2])
        return value

    def refresh(self, data, scan, join):
        nodes, p = self.nodes, self.base
        if len(self.dirty) == 1:
            block, pos = self.dirty.popitem()
            i = p + block
            value = self._repair(block, pos, data, scan, join)
            while value is not nodes[i]:
                nodes[i] = value
                i >>= 1
                if not i:
                    break
                value = join(nodes[2 * i], nodes[2 * i + 1])
            return
        parents = set()
        for block, pos in self.dirty.items():
            value = self._repair(block, pos, data, scan, join)
            i = p + block
            if value is not nodes[i]:
                nodes[i] = value
                parents.add(i >> 1)
        self.dirty.clear()
        while parents:
            layer, parents = parents, set()
            for i in layer:
                value = join(nodes[2 * i], nodes[2 * i + 1])
                if value is not nodes[i]:
                    nodes[i] = value
                    if i > 1:
                        parents.add(i >> 1)

    def fold(self, first, end, join, identity):
        nodes = self.nodes
        a, b = first + self.base, end + self.base
        left = right = identity
        while a < b:
            if a & 1:
                left = join(left, nodes[a])
                a += 1
            if b & 1:
                b -= 1
                right = join(nodes[b], right)
            a >>= 1
            b >>= 1
        return join(left, right)


class _Atom:
    """Discovered edges, routes to a cycle and recent requests for one item."""

    def __init__(self, index, item):
        self.index, self.item = index, item
        self.edges = {}
        self.routes = {}
        self.answers = {}

    def edge(self, state, scan):
        pair = self.edges.get(state)
        if pair is None:
            pair = self.edges[state] = scan(self.item, self.index, state)
        return pair

    def _link(self, path, route, join):
        distance, value, cycle = route
        for state in reversed(path):
            edge = self.edges[state][1]
            value = join(edge, value) if distance else edge
            distance += 1
            self.routes[state] = distance, value, cycle

    def _discover(self, start, count, scan, join, identity):
        path, seen = [], {}
        state = start
        while state not in self.routes and state not in seen:
            if len(path) == count:
                return
            seen[state] = len(path)
            path.append(state)
            state = self.edge(state, scan)[0]
        if state in seen:
            pivot = seen[state]
            cycle = _Cycle(state, path[pivot:], self.edges, join, identity)
            route = self.routes[state] = 0, identity, cycle
            self._link(path[pivot + 1:], route, join)
            self._link(path[:pivot], route, join)
        else:
            self._link(path, self.routes[state], join)

    def advance(self, state, count, scan, join, identity):
        if count > 8:
            route = self.routes.get(state)
            if route is None:
                self._discover(state, count, scan, join, identity)
                route = self.routes.get(state)
            if route is not None and route[0] <= count:
                distance, bridge, cycle = route
                loops, tail = divmod(count - distance, cycle.period)
                end, value = cycle.prefix[tail]
                if loops:
                    whole = cycle.power(loops, join)
                    value = join(whole, value) if tail else whole
                if distance:
                    value = join(bridge, value) if count > distance else bridge
                return end, value
        # A short or unfinished path needs no additional navigation table.
        state, value = self.edge(state, scan)
        for _ in range(count - 1):
            state, step = self.edge(state, scan)
            value = join(value, step)
        return state, value


class _Cycle:
    """Share the same powers among all states reaching a common pivot."""

    def __init__(self, state, path, edges, join, identity):
        self.period = len(path)
        prefix = [(state, identity)]
        for s in path:
            end, value = edges[s]
            if len(prefix) > 1:
                value = join(prefix[-1][1], value)
            prefix.append((end, value))
        self.prefix = prefix
        self.powers = [value]
        self.recent = 1, value

    def power(self, n, join):
        if n == self.recent[0]:
            return self.recent[1]
        requested = n
        powers = self.powers
        top = n.bit_length() - 1
        while len(powers) <= top:
            powers.append(join(powers[-1], powers[-1]))
        value = powers[top]
        n -= 1 << top
        while n:
            k = n.bit_length() - 1
            value = join(value, powers[k])
            n -= 1 << k
        self.recent = requested, value
        return value
