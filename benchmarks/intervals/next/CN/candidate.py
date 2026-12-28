"""Online interval summaries for trusted associative scanners."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Atom:
    """Each discovered state owns a vector of successively doubled lengths."""

    __slots__ = ("piece", "index", "rows", "scan", "join")

    def __init__(self, item, index, scan, join):
        self.piece = (item,)
        self.index = index
        self.rows = {}
        self.scan = scan
        self.join = join

    def extend(self, state, level):
        rows = self.rows
        row = rows.get(state)
        if row is None:
            row = rows[state] = [self.scan(self.piece, self.index, state)]
        while len(row) <= level:
            mid, left = row[-1]
            half = len(row) - 1
            other = rows.get(mid)
            if other is None or len(other) <= half:
                other = self.extend(mid, half)
            end, right = other[half]
            row.append((end, self.join(left, right)))
        return row


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.stateless = states == 1
        # Power-of-two sampling with at most 2,048 complete cells.
        bits = max(4, (width - 1).bit_length() - 3, (self.n - 1).bit_length() - 11)
        self.step = 1 << bits
        self.row_limit = max(512, 2 * (self.n // self.step + 1))
        self.width = max(width, self.step)
        self.blocks = (self.n + self.width - 1) // self.width
        self.clear()

    def _reset_ranges(self):
        self.recent = {}
        self.rows = {}
        self.cells = {}

    def clear(self):
        self._reset_ranges()
        self.atoms = {}
        self.full = None
        self.tree = None
        self.dirty = set()

    def _raw(self, lo, hi, state=0):
        piece = self.data[lo:hi]
        return self.scan(piece if type(piece) is tuple else tuple(piece), lo, state)

    def _leg(self, row, key, cut):
        # Left keys are start positions. Right keys are negated stops.
        # In either coordinate system, increasing the key moves toward the cut.
        w = self.step
        left = key >= 0
        if cut - key <= 2 * w:
            result = self._raw(key, cut) if left else self._raw(-cut, -key)
            row[key] = result
            return result

        edge = key + (-key % w)
        at = edge
        while at < cut and at not in row:
            at += w
        acc = row[at] if at < cut else None
        cells = self.cells
        join = self.join
        while at > edge:
            at -= w
            start = at if left else -at - w
            cell = cells.get(start)
            if cell is None:
                cell = cells[start] = self._raw(start, start + w)
            if acc is None:
                acc = cell
            elif left:
                acc = (0, join(cell[1], acc[1]))
            else:
                acc = (0, join(acc[1], cell[1]))
            row[at] = acc
        if edge != key:
            if left:
                value = join(self._raw(key, edge)[1], acc[1])
            else:
                value = join(acc[1], self._raw(-edge, -key)[1])
            acc = row[key] = (0, value)
        return acc

    def _split(self, lo, hi, state):
        last = hi - 1
        bit = (lo ^ last).bit_length() - 1
        row = self.rows.get(bit)
        if row is None or len(row) >= self.row_limit:
            row = self.rows[bit] = {}
        if not self.stateless:
            cut = (last >> bit) << bit
            if cut not in row:
                row[cut] = None
                return self._raw(lo, hi, state)
            # A right leg may be shared even if the left inputs differ.
            a = row.get((lo, state))
            if a is None:
                a = row[lo, state] = self._raw(lo, cut, state)
            b = row.get((-hi, a[0]))
            if b is None:
                b = row[-hi, a[0]] = self._raw(cut, hi, a[0])
            return b[0], self.join(a[1], b[1])
        a, b = row.get(lo), row.get(-hi)
        if a is None or b is None:
            cut = (last >> bit) << bit
            # A positive cut cannot be a left endpoint at its own level.
            # Use that vacant key to defer building until a second miss here.
            if cut not in row:
                row[cut] = None
                return self._raw(lo, hi)
            if a is None:
                a = self._leg(row, lo, cut)
            if b is None:
                b = self._leg(row, -hi, -cut)
        return 0, self.join(a[1], b[1])

    def _whole(self):
        # A separate balanced reduction for repeated whole-array observations.
        w = self.width
        size = 1 << (self.blocks - 1).bit_length()
        tree = self.tree
        if tree is None:
            tree = self.tree = [None] * (size * 2)
            for i in range(self.blocks):
                tree[size + i] = self._raw(i * w, (i + 1) * w)
            nodes = range(size - 1, 0, -1)
        else:
            nodes = set()
            for i in self.dirty:
                tree[size + i] = self._raw(i * w, (i + 1) * w)
                j = (size + i) >> 1
                while j and j not in nodes:
                    nodes.add(j)
                    j >>= 1
            nodes = sorted(nodes, reverse=True)
        for j in nodes:
            a, b = tree[2 * j], tree[2 * j + 1]
            tree[j] = a if b is None else (0, self.join(a[1], b[1]))
        return tree[1]

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if length <= 12:
            if type(self.data) is tuple:
                return self.scan(self.data[lo:hi], lo, state)
            return self.scan(tuple(self.data[lo:hi]), lo, state)

        if length == self.n and self.stateless:
            if self.full is None or self.dirty:
                if self.full is not None and 2 * len(self.dirty) < self.blocks:
                    self.full = self._whole()
                else:
                    self.tree = None
                    self.full = self._raw(lo, hi)
                self.dirty.clear()
            return self.full

        key = lo, hi, state
        result = self.recent.get(key)
        if result is None:
            if length < 3 * self.step:
                result = self._raw(lo, hi, state)
            else:
                result = self._split(lo, hi, state)
            if len(self.recent) >= 1024:
                self.recent.clear()
            self.recent[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        self._reset_ranges()
        for i, value in edits:
            self.data[i] = value
            if self.full is not None:
                self.dirty.add(i // self.width)
            if self.atoms:
                self.atoms.pop(i, None)

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) >= 128:
                self.atoms.clear()
            atom = self.atoms[index] = _Atom(self.data[index], index, self.scan, self.join)
        rows = atom.rows
        answer = None
        while count:
            bit = count.bit_length() - 1
            row = rows.get(state)
            if row is None or len(row) <= bit:
                row = atom.extend(state, bit)
            pair = row[bit]
            state = pair[0]
            answer = pair if answer is None else (state, self.join(answer[1], pair[1]))
            count ^= 1 << bit
        return answer
