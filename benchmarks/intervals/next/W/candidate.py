"""Demand-driven interval summaries and repetition of immutable atoms."""


class _Atom:
    """Lazy jumps for short requests, shared cycle summaries for long ones."""

    __slots__ = ('piece', 'index', 'scan', 'join', 'rows', 'paths', 'recent')

    def __init__(self, item, index, scan, join):
        self.piece = (item,)
        self.index = index
        self.scan = scan
        self.join = join
        self.rows = {}
        self.paths = {}
        self.recent = {}

    def _grow(self, q, level):
        # A row holds consecutive powers of two from one incoming state.
        rows = self.rows
        row = rows.get(q)
        if row is None:
            row = rows[q] = [self.scan(self.piece, self.index, q)]
        while len(row) <= level:
            lower = len(row) - 1
            mid, left = row[lower]
            right = rows.get(mid)
            if right is None or len(right) <= lower:
                right = self._grow(mid, lower)
            end, value = right[lower]
            row.append((end, self.join(left, value)))
        return row

    def _trace(self, q):
        # Stop at a known path or at the first repeated state.
        origin = q
        path = {}
        paths = self.paths
        while q not in path and q not in paths:
            row = self.rows.get(q)
            if row is None:
                row = self.rows[q] = [self.scan(self.piece, self.index, q)]
            path[q] = row[0]
            q = row[0][0]

        if q not in paths:
            # One canonical rotation for this cycle. Prefixes include the
            # exit state, and the last prefix is one complete turn.
            prefix = [path[q]]
            end, value = prefix[0]
            while end != q:
                end, part = path[end]
                value = self.join(value, part)
                prefix.append((end, value))
            paths[q] = (0, None, prefix, [value])

        distance, tail, prefix, powers = paths[q]
        for start, (_, part) in reversed(path.items()):
            if start == q:
                distance, tail = 0, None
            else:
                tail = self.join(part, tail) if distance else part
                distance += 1
                paths[start] = (distance, tail, prefix, powers)
        return paths[origin]

    def run(self, count, state, states):
        join = self.join
        if count >= 2 * states:
            info = self.paths.get(state)
            if info is None:
                info = self._trace(state)
            distance, total, prefix, powers = info
            turns, rest = divmod(count - distance, len(prefix))
            level = turns.bit_length() - 1
            while len(powers) <= level:
                powers.append(join(powers[-1], powers[-1]))
            value = powers[level]
            total = join(total, value) if distance else value
            turns ^= 1 << level
            while turns:
                level = turns.bit_length() - 1
                total = join(total, powers[level])
                turns ^= 1 << level
            if rest:
                state, value = prefix[rest - 1]
                total = join(total, value)
            else:
                state = prefix[-1][0]
            result = state, total
        else:
            result = None
            while count:
                level = count.bit_length() - 1
                row = self.rows.get(state)
                if row is None or len(row) <= level:
                    row = self._grow(state, level)
                pair = row[level]
                state = pair[0]
                result = pair if result is None else (state, join(result[1], pair[1]))
                count ^= 1 << level
        return result


class _View:
    __slots__ = ('data', 'scan', 'join', 'identity', 'states', 'n', 'width',
                 'leaves', 'tree', 'recent', 'previous', 'work', 'atoms',
                 'pending', 'misses')

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = max(32, width)
        self.states = states
        self.leaves = 1 << max(0, (self.n - 1) // self.width).bit_length()
        self.clear()

    def clear(self):
        self.atoms = {}
        self.tree = {}
        self.recent = {}
        self.previous = None
        self.work = 0
        self.pending = set()
        self.misses = 0

    def _part(self, node, lo, size, state):
        tree = self.tree
        slot = tree.get(node, False)
        if slot and slot[0] == state:
            return slot[1]
        # A missing span is a single cold scan. Only a path marked by
        # sparse replacements is split into its two children.
        if slot is None:
            half = size >> 1
            result = self._part(node * 2, lo, half, state)
            if lo + half < self.n:
                end, right = self._part(node * 2 + 1, lo + half, half, result[0])
                result = end, self.join(result[1], right)
        else:
            result = self.scan(tuple(self.data[lo:lo + size]), lo, state)
        tree[node] = (state, result)
        return result

    def _range(self, lo, hi, state):
        # Defer path work until an indexed query actually needs the tree.
        # A node marked for repair always has marked ancestors.
        tree = self.tree
        if self.pending:
            for block in self.pending:
                node = self.leaves + block
                tree.pop(node, None)
                node >>= 1
                while node and tree.get(node, False) is not None:
                    tree[node] = None
                    node >>= 1
            self.pending.clear()
        if lo == 0 and hi == self.n:
            return self._part(1, 0, self.leaves * self.width, state)
        # Pick a common scale for similar lengths. At most seven aligned
        # cells and two short edges enter the ordered fold.
        level = ((hi - lo) // (4 * self.width)).bit_length() - 1
        size = self.width << level
        start = (lo + size - 1) // size
        stop = hi // size
        first = start * size
        pair = None
        if first != lo:
            pair = self.scan(tuple(self.data[lo:first]), lo, state)
            state = pair[0]
        base = self.leaves >> level
        reused = False
        for block in range(start, stop):
            node = base + block
            slot = tree.get(node)
            if slot and slot[0] == state:
                current = slot[1]
                reused = True
            else:
                current = self._part(node, block * size, size, state)
            state = current[0]
            pair = current if pair is None else (state, self.join(pair[1], current[1]))
        last = stop * size
        if last != hi:
            state, value = self.scan(tuple(self.data[last:hi]), last, state)
            pair = state, self.join(pair[1], value)
        self.misses = 0 if reused else self.misses + 1
        return pair

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.identity
        length = hi - lo
        if length < self.width and length < self.n:
            return self.scan(tuple(self.data[lo:hi]), lo, state)
        key = lo, hi, state
        found = self.recent.get(key)
        if found is not None:
            return found
        admit = False
        if length >= 4 * self.width:
            prev = self.previous
            admit = self.work >= self.n or (
                prev is not None and 2 * (min(hi, prev[1]) - max(lo, prev[0])) >= length)
            self.previous = lo, hi
            self.work = min(self.n, self.work + length)
            # After two partial covers with no hits, scan four directly.
            if length < self.n and self.misses >= 2:
                self.misses = (self.misses + 1) % 6
                admit = False
        if admit:
            result = self._range(lo, hi, state)
        else:
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = result
        return result

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) == 64:
                self.atoms.pop(next(iter(self.atoms)))
            atom = _Atom(self.data[index], index, self.scan, self.join)
            self.atoms[index] = atom
        if count == 1:
            row = atom.rows.get(state)
            if row is None:
                row = atom.rows[state] = [self.scan(atom.piece, index, state)]
            return row[0]
        key = count, state
        found = atom.recent.get(key)
        if found is not None:
            return found
        result = atom.run(count, state, self.states)
        if len(atom.recent) == 128:
            atom.recent.clear()
        atom.recent[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            data = self.data = list(data)
        if self.previous is None and not self.atoms and not self.recent:
            for pos, value in edits:
                data[pos] = value
            return
        changed = False
        tracked = self.previous is not None
        pending = self.pending
        atoms = self.atoms
        for pos, value in edits:
            if data[pos] is value:
                continue
            data[pos] = value
            changed = True
            if atoms:
                atoms.pop(pos, None)
            if tracked:
                pending.add(pos // self.width)
        if not changed:
            return
        self.recent.clear()
        if tracked and 4 * len(pending) * self.width >= self.n:
            pending.clear()
            self.tree.clear()
            self.previous = None
            self.work = 0
            self.misses = 0


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)
