"""Ordered scans with flat reduction buffers, split tables and finite orbits."""


class _Whole:
    """A balanced reduction with one preallocated bottom-up repair queue."""

    __slots__ = ("size", "values", "marked", "queue", "used")

    def __init__(self, engine):
        w = engine.width
        blocks = (engine.n + w - 1) // w
        size = self.size = 1 << (blocks - 1).bit_length()
        values = self.values = [engine.identity] * (size * 2)
        self.marked = bytearray(size * 2)
        self.queue = [0] * (size * 2)
        self.used = 0
        for j in range(blocks):
            values[size + j] = engine.raw(j * w, (j + 1) * w, 0)[1]
        join = engine.join
        for i in range(size - 1, 0, -1):
            values[i] = join(values[2 * i], values[2 * i + 1])

    def mark(self, block):
        i = self.size + block
        if not self.marked[i]:
            self.marked[i] = 1
            self.queue[self.used] = i
            self.used += 1

    def reduce(self, engine):
        values, marks, queue = self.values, self.marked, self.queue
        end, size = self.used, self.size
        w, join = engine.width, engine.join
        j = 0
        while j < end:
            i = queue[j]
            j += 1
            marks[i] = 0
            if i >= size:
                lo = (i - size) * w
                new = engine.raw(lo, lo + w, 0)[1]
            else:
                new = join(values[2 * i], values[2 * i + 1])
            if new is values[i]:
                continue
            values[i] = new
            parent = i >> 1
            if parent and not marks[parent]:
                marks[parent] = 1
                queue[end] = parent
                end += 1
        self.used = 0
        return 0, values[1]


class _Bands:
    """Lazy disjoint sparse table. Store contributions directly in flat rows."""

    __slots__ = ("width", "gap", "leaves", "rows")

    def __init__(self, n, width):
        w = self.width = max(width // 2, n.bit_length())
        self.gap = object()
        blocks = (n + w - 1) // w
        self.leaves = [self.gap] * blocks
        self.rows = [None] * blocks.bit_length()

    def _leaf(self, e, i):
        value = self.leaves[i]
        if value is self.gap:
            lo = i * self.width
            value = self.leaves[i] = e.raw(lo, lo + self.width, 0)[1]
        return value

    def read(self, e, lo, hi, state):
        w, gap = self.width, self.gap
        a = (lo + w - 1) // w
        b = (hi - 1) // w if hi == e.n else hi // w - 1
        if a > b:
            return e.raw(lo, hi, 0)
        join = e.join
        if a == b:
            value = self._leaf(e, a)
        else:
            level = (a ^ b).bit_length() - 1
            mid = (b >> level) << level
            row = self.rows[level]
            if row is None:
                row = self.rows[level] = [gap] * len(self.leaves)
            # Extend the two already-filled halves outwards from the split.
            if row[a] is gap:
                k = a
                while k + 1 < mid and row[k + 1] is gap:
                    k += 1
                while k >= a:
                    v = self._leaf(e, k)
                    row[k] = v if k + 1 == mid else join(v, row[k + 1])
                    k -= 1
            if row[b] is gap:
                k = b
                while k > mid and row[k - 1] is gap:
                    k -= 1
                while k <= b:
                    v = self._leaf(e, k)
                    row[k] = v if k == mid else join(row[k - 1], v)
                    k += 1
            value = join(row[a], row[b])
        if lo < a * w:
            value = join(e.raw(lo, a * w, 0)[1], value)
        if (b + 1) * w < hi:
            value = join(value, e.raw((b + 1) * w, hi, 0)[1])
        return 0, value


class _Tiles:
    """Bounded transition slots for scans that carry a state between blocks."""

    __slots__ = ("tags", "answers")

    def __init__(self, e):
        w = 2 * e.width
        slots = e.ways * ((e.n + w - 1) // w)
        self.tags = [-1] * slots
        self.answers = [None] * slots

    def read(self, e, lo, hi, state):
        w, ways = 2 * e.width, e.ways
        i = lo
        while i < hi:
            block, offset = divmod(i, w)
            stop = min((block + 1) * w, e.n)
            if offset or stop > hi:
                stop = min(stop, hi)
                state, value = e.raw(i, stop, state)
            else:
                key = block * ways + state % ways
                if self.tags[key] != state:
                    self.answers[key] = e.raw(i, stop, state)
                    self.tags[key] = state
                state, value = self.answers[key]
            total = value if i == lo else e.join(total, value)
            i = stop
        return state, total


class _Atom:
    __slots__ = ("piece", "steps", "paths", "ring")

    def __init__(self, item):
        self.piece = (item,)
        self.steps = {}
        self.paths = {}
        self.ring = None


class _Path:
    """One incoming state, a growing walk and powers of a single closed cycle."""

    __slots__ = ("walk", "seen", "start", "cycle", "powers", "ends", "last", "answer")

    def __init__(self, state, identity):
        self.walk = [(state, identity)]
        self.seen = {state: 0}
        self.start = None
        self.last = 0

    def read(self, e, index, atom, count):
        walk = self.walk
        if count < len(walk):
            return walk[count]
        if count == self.last:
            return self.answer

        join = e.join
        seen = self.seen
        if self.start is None:
            steps = atom.steps
            while len(walk) <= count:
                state, total = walk[-1]
                step = steps.get(state)
                if step is None:
                    step = steps[state] = e.scan(atom.piece, index, state)
                q, value = step
                walk.append(step if len(walk) == 1 else (q, join(total, value)))
                e.cost += 1
                if q in seen:
                    self.start = seen[q]
                    self.powers = []
                    self.ends = []
                    atom.ring = self
                    break
                seen[q] = len(walk) - 1
            if count < len(walk):
                return walk[count]

        answer = self.rounds(e, atom, count - self.start)
        if self.start:
            answer = answer[0], join(walk[self.start][1], answer[1])
        self.last, self.answer = count, answer
        return answer

    def rotated(self, e, atom, remaining, count):
        # A different start on this cycle can reach its origin via a suffix.
        ends, walk = self.ends, self.walk
        while len(ends) < remaining:
            step = atom.steps[walk[-2 - len(ends)][0]][1]
            ends.append(e.join(step, ends[-1]) if ends else step)
        value = ends[remaining - 1]
        if count == remaining:
            return walk[self.start][0], value
        q, tail = self.rounds(e, atom, count - remaining)
        return q, e.join(value, tail)

    def rounds(self, e, atom, count):
        start, walk, join = self.start, self.walk, e.join
        powers = self.powers
        if not powers:
            if start:
                # No inverse is available to subtract the transient prefix.
                cycle = self.cycle = [e.identity]
                for j in range(start, len(walk) - 1):
                    v = atom.steps[walk[j][0]][1]
                    cycle.append(v if j == start else join(cycle[-1], v))
                powers.append(cycle[-1])
            else:
                powers.append(walk[-1][1])
        laps, tail = divmod(count, len(walk) - 1 - start)
        if not laps:
            return walk[start + tail][0], self.cycle[tail] if start else walk[tail][1]
        level = laps.bit_length() - 1
        while len(powers) <= level:
            powers.append(join(powers[-1], powers[-1]))
            e.cost += 1
        value = powers[level]
        laps -= 1 << level
        while laps:
            level = laps.bit_length() - 1
            value = join(value, powers[level])
            laps -= 1 << level
        if tail:
            value = join(value, self.cycle[tail] if start else walk[tail][1])
        return walk[start + tail][0], value


class _Index:
    __slots__ = ("data", "scan", "join", "identity", "width", "n", "ways",
                 "whole", "bands", "traffic", "recent", "lo", "hi", "state",
                 "atoms", "cost", "limit")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan, self.join, self.identity = scan, join, identity
        self.n, self.width, self.ways = len(items), width, min(4, states)
        self.limit = max(8192, 4 * states)
        self.clear()

    def clear(self):
        self.whole = self.bands = self.recent = None
        self.traffic = self.cost = 0
        self.atoms = {}

    def raw(self, lo, hi, state):
        data = self.data
        if not lo and hi >= self.n:
            piece = tuple(data)
        else:
            piece = data[lo:hi]
            if type(piece) is list:
                piece = tuple(piece)
        return self.scan(piece, lo, state)

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if self.recent is not None and lo == self.lo and hi == self.hi and state == self.state:
            return self.recent
        if length < 2 * self.width:
            result = self.raw(lo, hi, state)
        elif length == self.n and self.ways == 1:
            if self.whole is None and type(self.data) is list:
                self.whole = _Whole(self)
            if self.whole is None:
                result = self.raw(0, hi, 0)
            else:
                result = self.whole.reduce(self)
        else:
            if self.bands is None:
                self.traffic += length
                if self.traffic > self.n:
                    self.bands = _Bands(self.n, self.width) if self.ways == 1 else _Tiles(self)
            if self.bands is None:
                result = self.raw(lo, hi, state)
            else:
                result = self.bands.read(self, lo, hi, state)
        self.lo, self.hi, self.state, self.recent = lo, hi, state, result
        return result

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atoms = self.atoms
        if self.cost >= self.limit:
            atoms.clear()
            self.cost = 0
        atom = atoms.get(index)
        if atom is None:
            atom = atoms[index] = _Atom(self.data[index])
            self.cost += 1
        if count == 1:
            result = atom.steps.get(state)
            if result is None:
                result = atom.steps[state] = self.scan(atom.piece, index, state)
                self.cost += 1
            return result
        path = atom.paths.get(state)
        if atom.ring is not None and (path is None or path.start is None):
            ring = atom.ring
            pos = ring.seen.get(state, -1)
            if pos >= ring.start:
                if pos == ring.start:
                    return ring.rounds(self, atom, count)
                remaining = len(ring.walk) - 1 - pos
                if count >= remaining:
                    return ring.rotated(self, atom, remaining, count)
        if path is None:
            path = atom.paths[state] = _Path(state, self.identity)
        return path.read(self, index, atom, count)

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        whole = self.whole
        atoms = self.atoms
        changed = False
        for pos, item in edits:
            if data[pos] is item:
                continue
            if type(data) is tuple:
                data = self.data = list(data)
            data[pos] = item
            changed = True
            if atoms:
                atoms.pop(pos, None)
            if whole is not None:
                whole.mark(pos // self.width)
        if changed:
            self.recent = self.bands = None
            self.traffic = 0


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)
