"""Endpoint summaries for intervals and shared cycle summaries for powers."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.single = states == 1
        self.short = min(64, width)
        self.shift = self.short.bit_length() - 1
        self.limit = max(8192, 8 * ((self.n + width - 1) // width))
        self.clear()

    def clear(self):
        self.recent = {}
        self.tiles = {}
        self.pivots = {}
        self.entries = 0
        self.atoms = {}

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = (lo, hi) if self.single else (lo, hi, state)
        recent = self.recent
        small = hi - lo <= self.short
        data = self.data
        local = small and type(data) is list
        if local:
            # After the first edit, let distant writes leave short hits alone.
            tile = lo >> 6
            bounds = self.tiles.get(tile)
            if bounds is None:
                if len(self.tiles) == 64:
                    self.tiles.clear()
                self.tiles[tile] = bounds = [lo, hi, {}]
            recent = bounds[2]
        pair = recent.get(key)
        if pair is not None:
            return pair
        if small:
            piece = data[lo:hi] if type(data) is tuple else tuple(data[lo:hi])
            pair = self.scan(piece, lo, state)
        else:
            pair = self._cross(lo, hi, state)
            if self.entries > self.limit:
                self.pivots.clear()
                self.entries = 0
        if len(recent) == (64 if local else 512):
            recent.clear()
            if local:
                bounds[0], bounds[1] = lo, hi
        if local:
            if lo < bounds[0]:
                bounds[0] = lo
            if hi > bounds[1]:
                bounds[1] = hi
        recent[key] = pair
        return pair

    def _side(self, lo, hi, state):
        if hi - lo > self.width:
            return self._cross(lo, hi, state)
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _cross(self, lo, hi, state):
        # Highest differing bit of the two included endpoints selects
        # a unique interior cut. Its low set bit is its maximum arm length.
        last = hi - 1
        cut = last & (-1 << ((lo ^ last).bit_length() - 1))
        banks = self.pivots.get(cut)
        if banks is None:
            self.pivots[cut] = banks = ({}, {})
        left, right = banks
        key = lo if self.single else (lo, state)
        first = left.get(key)
        if first is None:
            left[key] = first = self._side(lo, cut, state)
            self.entries += 1
        mid = first[0]
        key = hi if self.single else (hi, mid)
        second = right.get(key)
        if second is None:
            right[key] = second = self._side(cut, hi, mid)
            self.entries += 1
        return second[0], self.join(first[1], second[1])

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            self.data = data = list(data)
        self.recent.clear()
        pivots, atoms = self.pivots, self.atoms
        tiles = self.tiles
        touched = set()
        shift = self.shift
        for i, value in edits:
            data[i] = value
            if tiles:
                tile = i >> 6
                for t in (tile, tile - 1):
                    bounds = tiles.get(t)
                    if bounds is not None and bounds[0] <= i < bounds[1]:
                        del tiles[t]
            if atoms:
                atoms.pop(i, None)
            if pivots:
                touched.add(i >> shift)

        # Each edit belongs to just one possible side at each scale.
        if (len(touched) << (shift + 1)) >= self.n:
            pivots.clear()
            self.entries = 0
            return
        while touched and (1 << shift) < self.n and pivots:
            parents = set()
            for cell in touched:
                cut = (cell | 1) << shift
                banks = pivots.get(cut)
                if banks is not None:
                    side = banks[cell & 1]
                    self.entries -= len(side)
                    side.clear()
                    if not banks[0] and not banks[1]:
                        del pivots[cut]
                parents.add(cell >> 1)
            touched = parents
            shift += 1

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        atoms = self.atoms
        atom = atoms.get(index)
        if atom is None:
            if len(atoms) == 128:
                atoms.clear()
            atom = atoms[index] = _Atom(self, index)
        if count == 1:
            return atom.step(state)
        key = count if self.single else (state, count)
        answer = atom.recent.get(key)
        if answer is None:
            answer = atom.run(state, count)
            if len(atom.recent) == 128:
                atom.recent.clear()
            atom.recent[key] = answer
        return answer


class _Atom:
    """A lazily reached functional graph at one absolute position."""

    def __init__(self, engine, index):
        self.scan, self.join = engine.scan, engine.join
        self.identity = engine.identity
        self.index = index
        self.piece = (engine.data[index],)
        self.dense = engine.states <= 64
        self.edges = [None] * engine.states if self.dense else {}
        self.routes = {}
        self.recent = {}

    def step(self, state):
        edges = self.edges
        pair = edges[state] if self.dense else edges.get(state)
        if pair is None:
            edges[state] = pair = self.scan(self.piece, self.index, state)
        return pair

    def _attach(self, path, target):
        # Each route gives distance, ordered contribution and shared cycle.
        distance, suffix, cycle = self.routes[target]
        for state in reversed(path):
            value = self.edges[state][1]
            suffix = self.join(value, suffix) if distance else value
            distance += 1
            self.routes[state] = distance, suffix, cycle

    def _discover(self, start, count):
        seen, path = {}, []
        state = start
        while state not in seen and state not in self.routes:
            if len(path) == count:
                return
            seen[state] = len(path)
            path.append(state)
            state = self.step(state)[0]

        if state in seen:
            # One anchor per cycle. All entrances share its powers.
            pos = seen[state]
            prefix = [(state, self.identity)]
            for s in path[pos:]:
                end, value = self.edges[s]
                if len(prefix) > 1:
                    value = self.join(prefix[-1][1], value)
                prefix.append((end, value))
            cycle = prefix, [prefix[-1][1]]
            self.routes[state] = 0, self.identity, cycle
            self._attach(path[pos + 1:], state)
            self._attach(path[:pos], state)
        else:
            self._attach(path, state)

    def run(self, state, count):
        if count > 4 and state not in self.routes:
            self._discover(state, count)
        route = self.routes.get(state)
        join = self.join
        if route is None or count < route[0]:
            state, total = self.step(state)
            for _ in range(1, count):
                state, value = self.step(state)
                total = join(total, value)
            return state, total

        distance, before, (prefix, powers) = route
        turns, tail = divmod(count - distance, len(prefix) - 1)
        end, total = prefix[tail]
        # Compose whole tours before the final incomplete tour.
        if turns:
            while len(powers) < turns.bit_length():
                powers.append(join(powers[-1], powers[-1]))
            bit = turns.bit_length() - 1
            loops = powers[bit]
            turns ^= 1 << bit
            while turns:
                bit = turns.bit_length() - 1
                loops = join(loops, powers[bit])
                turns ^= 1 << bit
            total = join(loops, total) if tail else loops
        if distance:
            total = join(before, total) if count > distance else before
        return end, total
