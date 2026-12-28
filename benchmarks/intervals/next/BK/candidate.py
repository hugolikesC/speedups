"""Indexed interval summaries and shared powers of a canonical cycle."""


class _Runs:
    """One fixed position. Only callbacks on this exact singleton are cached."""

    __slots__ = ('piece', 'offset', 'scan', 'join', 'identity', 'edges',
                 'paths', 'jumps', 'counts', 'answers')

    def __init__(self, engine, index):
        self.piece = (engine.data[index],)
        self.offset = index
        self.scan = engine.scan
        self.join = engine.join
        self.identity = engine.identity
        self.edges = [None] * engine.states
        self.paths = [None] * engine.states
        self.jumps = [self.edges]
        self.counts = [0] * (7 * engine.states)
        self.answers = [None] * len(self.counts)

    def edge(self, s):
        pair = self.edges[s]
        if pair is None:
            pair = self.scan(self.piece, self.offset, s)
            self.edges[s] = pair
        return pair

    def jump(self, level, s):
        """Short runs need only the requested powers below the state count."""
        row = self.jumps[level]
        pair = row[s]
        if pair is None:
            if level:
                mid, a = self.jump(level - 1, s)
                end, b = self.jump(level - 1, mid)
                pair = end, self.join(a, b)
            else:
                pair = self.scan(self.piece, self.offset, s)
            row[s] = pair
        return pair

    def discover(self, s):
        # Trace only unknown states until a known path or a cycle is reached.
        positions = [-1] * len(self.edges)
        walk = []
        paths = self.paths
        join = self.join
        while paths[s] is None and positions[s] == -1:
            positions[s] = len(walk)
            walk.append(s)
            s = self.edge(s)[0]

        if paths[s] is None:
            # Pick one anchor for this entire component. Only whole laps
            # starting at the anchor can share the same ordered product.
            prefix = [(s, self.identity)]
            first = positions[s]
            for i in range(first, len(walk)):
                dest, value = self.edges[walk[i]]
                total = value if i == first else join(total, value)
                if dest != s:
                    prefix.append((dest, total))
            # Two parity slots hold whole-lap results. Starting at different
            # places on the cycle can change the quotient by at most one.
            cycle = prefix, [total], [0, None, 0, None]
            paths[s] = (0, self.identity, cycle)

        # Every other vertex reaches a described successor in reverse order.
        for u in reversed(walk):
            if paths[u] is None:
                dest, value = self.edges[u]
                distance, tail, cycle = paths[dest]
                if distance:
                    value = join(value, tail)
                paths[u] = (distance + 1, value, cycle)

    def solve(self, count, s):
        if count == 1:
            return self.edge(s)
        # Fixed slots per incoming state. Always check the full count.
        key = 7 * s + count % 7
        if self.counts[key] == count:
            return self.answers[key]

        path = self.paths[s]
        if path is None and count >= len(self.edges):
            self.discover(s)
            path = self.paths[s]

        if path is None or count < path[0]:
            # No need to discover the rest of a long tail for a short request.
            bit = count.bit_length() - 1
            while len(self.jumps) <= bit:
                self.jumps.append([None] * len(self.edges))
            result = self.jump(bit, s)
            remaining = count - (1 << bit)
            if remaining:
                end, total = result
                while remaining:
                    bit = remaining.bit_length() - 1
                    end, more = self.jump(bit, end)
                    total = self.join(total, more)
                    remaining -= 1 << bit
                result = end, total
        else:
            distance, total, cycle = path
            prefix, powers, cache = cycle
            laps, extra = divmod(count - distance, len(prefix))
            end, rest = prefix[extra]
            if laps:
                join = self.join
                pos = (laps & 1) * 2
                if cache[pos] != laps:
                    bit = laps.bit_length() - 1
                    while len(powers) <= bit:
                        powers.append(join(powers[-1], powers[-1]))
                    value = powers[bit]
                    remaining = laps - (1 << bit)
                    while remaining:
                        bit = remaining.bit_length() - 1
                        value = join(value, powers[bit])
                        remaining -= 1 << bit
                    cache[pos] = laps
                    cache[pos + 1] = value
                value = cache[pos + 1]
                total = join(total, value) if distance else value
                if extra:
                    total = join(total, rest)
            elif extra:
                total = self.join(total, rest) if distance else rest
            result = end, total
        self.counts[key] = count
        self.answers[key] = result
        return result


class _Intervals:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.blocks = (self.n + width - 1) // width
        self.max_runs = min(self.n, 2048 // states)
        self.clear()

    def clear(self):
        self.levels = []
        self.tags = []
        self.whole = None
        self.recent = {}
        self.runs = []

    def _raw(self, start, stop, state):
        return self.scan(tuple(self.data[start:stop]), start, state)

    def _node(self, level, index, state):
        # Tags: 0 vacant, 1+s singleton, 255 multiple states.
        # A one-state tree stores the contribution itself, even if None.
        bank = self.levels[level]
        tags = self.tags[level]
        tag = tags[index]
        if tag == state + 1:
            return bank[index]
        if tag == 255:
            pair = bank[index][state]
            if pair is not None:
                return pair

        if level:
            child = index * 2
            result = self._node(level - 1, child, state)
            if child + 1 < len(self.levels[level - 1]):
                if self.states == 1:
                    result = self.join(result, self._node(level - 1, child + 1, 0))
                else:
                    end, right = self._node(level - 1, child + 1, result[0])
                    result = end, self.join(result[1], right)
        else:
            start = index * self.width
            pair = self._raw(start, start + self.width, state)
            result = pair[1] if self.states == 1 else pair

        if not tag:
            bank[index] = result
            tags[index] = state + 1
        else:
            if tag != 255:
                row = [None] * self.states
                row[tag - 1] = bank[index]
                bank[index] = row
                tags[index] = 255
            bank[index][state] = result
        return result

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.identity
        width = self.width
        whole = lo == 0 and hi == self.n
        if not whole and hi - lo < 2 * width:
            return self._raw(lo, hi, state)
        if whole and self.whole is not None:
            return self.whole
        if not self.levels:
            size = self.blocks
            while size:
                self.levels.append([None] * size)
                self.tags.append(bytearray(size))
                if size == 1:
                    break
                size = (size + 1) // 2
        if whole:
            result = self._node(len(self.levels) - 1, 0, state)
            if self.states != 1:
                return result
            self.whole = (0, result)
            return self.whole

        key = (lo * (self.n + 1) + hi) * self.states + state
        cached = self.recent.get(key)
        if cached is not None:
            return cached

        # Maximal aligned nodes, ordered from left to right. The final
        # physical block can be shorter than width and still be a whole leaf.
        begin = (lo + width - 1) // width
        stop = self.blocks if hi == self.n else hi // width
        have = lo != begin * width
        if have:
            state, total = self._raw(lo, begin * width, state)
        while begin < stop:
            level = (stop - begin).bit_length() - 1
            if begin:
                level = min(level, (begin & -begin).bit_length() - 1)
            part = self._node(level, begin >> level, state)
            if self.states != 1:
                state, part = part
            total = self.join(total, part) if have else part
            have = True
            begin += 1 << level
        if stop * width < hi:
            state, part = self._raw(stop * width, hi, state)
            total = self.join(total, part)
        if len(self.recent) == 32:
            self.recent.clear()
        self.recent[key] = pair = state, total
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        if not self.runs:
            self.runs = [None] * self.max_runs
        slot = index % self.max_runs
        bank = self.runs[slot]
        if bank is None or bank.offset != index:
            self.runs[slot] = bank = _Runs(self, index)
        return bank.solve(count, state)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        changed = False
        for index, item in edits:
            if data[index] is item:
                continue
            data[index] = item
            changed = True
            if self.runs:
                slot = index % self.max_runs
                bank = self.runs[slot]
                if bank is not None and bank.offset == index:
                    self.runs[slot] = None
            if self.tags:
                pos = index // self.width
                level = 0
                while level < len(self.tags) and self.tags[level][pos]:
                    self.tags[level][pos] = 0
                    self.levels[level][pos] = None
                    pos >>= 1
                    level += 1
        if changed:
            self.recent.clear()
            self.whole = None


def make(base, items, scan, join, identity, *, width=128, states=1):
    # Bound the width of dense state vectors. Sparse representations handle
    # very large declared state spaces without allocating their full domain.
    if states > 128:
        return base(items, scan, join, identity, width=width, states=states)
    return _Intervals(items, scan, join, identity, width, states)
