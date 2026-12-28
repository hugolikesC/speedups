"""Lazy state-indexed interval repair and finite-state repetition."""

from bisect import bisect_left


class _Span:
    __slots__ = ('lanes', 'valid', 'split')

    def __init__(self, size):
        self.lanes = [None] * size
        self.valid = 0
        self.split = False


class _Walk:
    """An incrementally explored orbit for one incoming state."""
    __slots__ = ('seen', 'path', 'cycle', 'powers')

    def __init__(self, state, identity):
        self.seen = {state: 0}
        self.path = [(state, identity)]
        self.cycle = None
        self.powers = []

    def run(self, atom, index, count, scan, join, identity):
        path = self.path
        while count >= len(path) and self.cycle is None:
            q, total = path[-1]
            edge = atom.steps.get(q)
            if edge is None:
                edge = atom.steps[q] = scan(atom.piece, index, q)
            r, value = edge
            path.append(edge if len(path) == 1 else (r, join(total, value)))
            first = self.seen.get(r)
            if first is None:
                self.seen[r] = len(path) - 1
                continue

            # The tail has no inverse. Build cycle prefixes from the saved
            # one-step edges, so the tail is never included in a power.
            if first == 0:
                cycle = path
            else:
                cycle = [(r, identity)]
                for j in range(first, len(path) - 1):
                    dest, part = atom.steps[path[j][0]]
                    cycle.append((dest, join(cycle[-1][1], part)))
            self.cycle = cycle
            self.powers.append(cycle[-1][1])
            self.seen = None

        if count < len(path):
            return path[count]
        cycle = self.cycle
        tail = len(path) - len(cycle)
        rounds, rest = divmod(count - tail, len(cycle) - 1)
        total = path[tail][1]
        powers = self.powers
        while len(powers) < rounds.bit_length():
            powers.append(join(powers[-1], powers[-1]))
        while rounds:
            bit = rounds.bit_length() - 1
            total = join(total, powers[bit])
            rounds -= 1 << bit
        state, part = cycle[rest]
        return state, join(total, part) if rest else total


class _Atom:
    __slots__ = ('piece', 'steps', 'walks', 'answers')

    def __init__(self, item):
        self.piece = (item,)
        self.steps = {}
        self.walks = {}
        self.answers = {}


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.lanes = min(states, 8)
        self.atom_limit = max(8, min(256, 4096 // states))
        # Cold leaves are whole pages. Two further splits are possible
        # for pages repeatedly touched by sparse edits.
        parts = 4 if width >= 16 else 1
        self.grain = (width + parts - 1) // parts
        self.width = self.grain * parts
        pages = (self.n + self.width - 1) // self.width
        self.base = 1 << max(0, pages - 1).bit_length()
        self.bottom = self.base * parts
        self.grains = (self.n + self.grain - 1) // self.grain
        self.clear()

    def clear(self):
        self.nodes = {}
        self.recent = {}
        self.atoms = {}
        self.defer = False

    def _block(self, node, lo, size, state):
        cell = self.nodes.get(node)
        if cell is None:
            cell = self.nodes[node] = _Span(self.lanes)
        lane = state % self.lanes
        flag = 1 << lane
        old = cell.lanes[lane]
        if old is not None and old[0] == state and cell.valid & flag:
            return old[1]

        left = right = None
        if size == self.grain or (size <= self.width and not cell.split):
            result = self.scan(tuple(self.data[lo:lo + size]), lo, state)
        else:
            half = size >> 1
            left = self._block(2 * node, lo, half, state)
            if lo + half >= self.n:
                result = left
            else:
                right = self._block(2 * node + 1, lo + half, half, left[0])
                if old is not None and old[2] is left and old[3] is right:
                    result = old[1]
                else:
                    result = (right[0], self.join(left[1], right[1]))

        # Reuse a result token only with the same exit state and the very
        # same immutable contribution. No contribution equality is required.
        if old is not None and old[1][0] == result[0] and old[1][1] is result[1]:
            result = old[1]
        cell.lanes[lane] = (state, result, left, right)
        cell.valid |= flag
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.defer:
            # A widespread rewrite may precede just one read. A second
            # distinct read lets us start indexing again.
            key = (lo, hi, state)
            if not self.recent:
                result = self.scan(tuple(self.data[lo:hi]), lo, state)
                self.recent[key] = result
                return result
            if key in self.recent:
                return self.recent[key]
            self.defer = False
        if lo == 0 and hi == self.n:
            return self._block(1, 0, self.base * self.width, state)
        key = (lo, hi, state)
        found = self.recent.get(key)
        if found is not None:
            return found
        width = self.width
        if hi - lo <= width:
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        else:
            first = (lo + width - 1) // width
            stop = (hi + width - 1) // width if hi == self.n else hi // width
            result = None
            if first * width > lo:
                result = self.scan(tuple(self.data[lo:first * width]), lo, state)
                state = result[0]
            while first < stop:
                pages = 1 << ((stop - first).bit_length() - 1)
                if first:
                    pages = min(pages, first & -first)
                node = (self.base + first) // pages
                part = self._block(node, first * width, pages * width, state)
                state = part[0]
                result = part if result is None else (state, self.join(result[1], part[1]))
                first += pages
            start = stop * width
            if start < hi:
                part = self.scan(tuple(self.data[start:hi]), start, state)
                result = part if result is None else (part[0], self.join(result[1], part[1]))
        if len(self.recent) >= 128:
            self.recent.clear()
        self.recent[key] = result
        return result

    def _invalidate(self, grain):
        node = self.bottom + grain
        cells = self.nodes
        # Skip finer levels that have not been materialized.
        cell = cells.get(node)
        while cell is None and node > self.base:
            node >>= 1
            cell = cells.get(node)
        while cell is not None and cell.valid:
            cell.valid = 0
            cell.split = True
            node >>= 1
            cell = cells.get(node)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        changed = []
        for i, value in (edits if len(edits) == 1 else dict(edits).items()):
            if data[i] is value:
                continue
            data[i] = value
            changed.append(i)
            self.atoms.pop(i, None)
        if not changed:
            return

        dirty = {i // self.grain for i in changed}
        self.defer = 2 * len(dirty) >= self.grains
        if self.defer:
            self.nodes.clear()
            self.recent.clear()
            return
        if self.nodes:
            for grain in dirty:
                self._invalidate(grain)
        if self.recent:
            changed.sort()
            for key in tuple(self.recent):
                i = bisect_left(changed, key[0])
                if i < len(changed) and changed[i] < key[1]:
                    del self.recent[key]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) >= self.atom_limit:
                self.atoms.pop(next(iter(self.atoms)))
            atom = self.atoms[index] = _Atom(self.data[index])
        if count == 1:
            edge = atom.steps.get(state)
            if edge is None:
                edge = atom.steps[state] = self.scan(atom.piece, index, state)
            return edge
        key = (state, count)
        found = atom.answers.get(key)
        if found is not None:
            return found
        walk = atom.walks.get(state)
        if walk is None:
            if len(atom.walks) == 8:
                atom.walks.pop(next(iter(atom.walks)))
            walk = atom.walks[state] = _Walk(state, self.identity)
        result = walk.run(atom, index, count, self.scan, self.join, self.identity)
        if len(atom.answers) == 64:
            atom.answers.clear()
        atom.answers[key] = result
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)
