"""Editable interval reduction with separate state and contribution repair."""

from functools import reduce


def _levels(values, join):
    """Each row stores prefixes local to groups of four adjacent children."""
    levels = []
    while len(values) > 1:
        prefixes = []
        parents = []
        for i, value in enumerate(values):
            acc = join(acc, value) if i % 4 else value
            prefixes.append(acc)
            if i % 4 == 3:
                parents.append(acc)
        if len(values) % 4:
            parents.append(acc)
        levels.append((values, prefixes, parents))
        values = parents
    return levels, values


def _propagate(levels, changed, join):
    """Inputs already contain all replacements. Visit each affected prefix once."""
    for values, prefixes, parents in levels:
        if not changed:
            break
        updates = []
        cursor = 0
        for i in changed:
            if i < cursor:
                continue
            group = i // 4
            end = min(4 * group + 4, len(values))
            while i < end:
                new = join(prefixes[i-1], values[i]) if i % 4 else values[i]
                if new is prefixes[i]:
                    i += 1
                    break
                prefixes[i] = new
                i += 1
            else:
                parents[group] = new
                updates.append(group)
            cursor = i
        changed = updates


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.states = states
        self.width = max(1, width // 2)
        self.blocks = (self.n + self.width - 1) // self.width
        self.threshold = 2 * width
        self.clear()

    def _forget_rows(self):
        self.path = self.leaves = self.levels = self.root = None
        self.points = None
        self.coverage = 0
        self.dirty = {}

    def clear(self):
        self._forget_rows()
        self.recent = {}
        self.atoms = {}
        self.spines = 0

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _build(self, state):
        leaves, path = [], [state]
        width = self.width
        for i in range(0, self.n, width):
            state, value = self._raw(i, i + width, state)
            path.append(state)
            leaves.append(value)
        self.levels, self.root = _levels(leaves, self.join)
        self.path, self.leaves = path, leaves
        if self.states == 1 and width > 2:
            self.points = [None] * self.blocks
        self.dirty.clear()

    def _point(self, block, lo):
        # Admit a fixed cut only on a second repair at the same position.
        pos = self.dirty[block]
        old = self.points[block]
        if pos < 0 or old is None or old[0] != pos:
            self.points[block] = None if pos < 0 else (pos,)
            return self._raw(lo, lo + self.width, 0)

        hi = min(self.n, lo + self.width)
        if len(old) == 1:
            left = self._raw(lo, pos, 0)[1] if pos > lo else self.identity
            right = self._raw(pos+1, hi, 0)[1] if pos+1 < hi else self.identity
        else:
            _, left, right, previous = old
        unit = self.scan((self.data[pos],), pos, 0)[1]
        # Try the longer context first without changing operand order.
        left_first = pos - lo >= hi - pos - 1
        part = self.join(left, unit) if left_first else self.join(unit, right)
        if len(old) > 1 and part is previous:
            return 0, self.leaves[block]
        self.points[block] = pos, left, right, part
        if left_first:
            return 0, self.join(part, right) if pos+1 < hi else part
        return 0, self.join(left, part) if lo < pos else part

    def _repair(self, initial):
        # The state path determines which callbacks to replay. A change of
        # state alone need not change any contribution to the reduction.
        path, leaves, width = self.path, self.leaves, self.width
        if path[0] != initial:
            path[0] = initial
            self.dirty[0] = -1
        changed = []
        through = -1
        for block in sorted(self.dirty):
            if block <= through:
                continue
            while block < self.blocks:
                i = block * width
                if self.points is not None:
                    state, value = self._point(block, i)
                else:
                    state, value = self._raw(i, i + width, path[block])
                through = block
                if value is not leaves[block]:
                    leaves[block] = value
                    changed.append(block)
                block += 1
                if state == path[block]:
                    break
                path[block] = state
        _propagate(self.levels, changed, self.join)
        self.dirty.clear()

    def _middle(self, first, stop):
        """Reduce whole blocks along the stored path, keeping operand order."""
        if stop == first + 1:
            return self.leaves[first]
        left, right = [], []
        for values, prefixes, _ in self.levels:
            if first % 4:
                end = min(stop, first + 4 - first % 4)
                left.extend(values[first:end])
                first = end
            if first == stop:
                break
            if stop % 4:
                right.append(prefixes[stop-1])
                stop -= stop % 4
            if first == stop:
                break
            first //= 4
            stop //= 4
        else:
            left.append(self.root[0])
        left.extend(reversed(right))
        return reduce(self.join, left)

    def _range(self, lo, hi, state):
        width = self.width
        first = (lo + width - 1) // width
        stop = self.blocks if hi == self.n else hi // width
        start, end = first * width, min(self.n, stop * width)
        if lo < start:
            state, head = self._raw(lo, start, state)
        if state != self.path[first]:
            state, value = self._raw(start, hi, state)
            return state, self.join(head, value) if lo < start else value
        value = self._middle(first, stop)
        if lo < start:
            value = self.join(head, value)
        state = self.path[stop]
        if end < hi:
            state, tail = self._raw(end, hi, state)
            value = self.join(value, tail)
        return state, value

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.identity
        key = lo, hi, state
        cached = self.recent.get(key)
        if cached is not None:
            return cached

        length = hi - lo
        whole = length == self.n
        if length >= self.threshold:
            if 2 * len(self.dirty) >= self.blocks:
                # Dense changes need not pay for another index immediately.
                self._forget_rows()
            elif self.path is None:
                if self.states == 1:
                    self.coverage += length
                if whole or (self.states == 1 and self.coverage >= self.n):
                    self._build(state)
            elif self.dirty or (whole and self.path[0] != state):
                self._repair(state if whole else self.path[0])

        if length < self.threshold or self.path is None:
            result = self._raw(lo, hi, state)
        elif whole:
            result = self.path[-1], self.root[0]
        else:
            result = self._range(lo, hi, state)
        if len(self.recent) >= 256:
            self.recent.clear()
        self.recent[key] = result
        return result

    def replace(self, edits):
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            if type(self.data) is tuple:
                self.data = list(self.data)
            self.data[pos] = item
            block = pos // self.width
            self.dirty[block] = pos if self.dirty.get(block, pos) == pos else -1
            if self.recent:
                self.recent.clear()
            if self.atoms:
                old = self.atoms.pop(pos, None)
                if old is not None:
                    self.spines -= len(old[1])

    def _power(self, index, piece, rows, state, level):
        powers = rows.get(state)
        if powers is None:
            powers = [self.scan(piece, index, state)]
            rows[state] = powers
            self.spines += 1
        while len(powers) <= level:
            previous = powers[-1]
            out, left = previous
            if out == state:
                right = left
            else:
                out, right = self._power(index, piece, rows, out, len(powers) - 1)
            combined = self.join(left, right)
            if out == previous[0] and combined is left:
                # Another equal-length piece gives the exact same pair.
                # All further multiples of that length do so by induction.
                powers.extend([previous] * (level + 1 - len(powers)))
                break
            powers.append((out, combined))
        return powers[level]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        entry = self.atoms.get(index)
        if entry is None:
            entry = (self.data[index],), {}, {}
            self.atoms[index] = entry
        piece, rows, memo = entry
        key = state, count
        hit = memo.get(key)
        if hit is not None:
            return hit
        level = count.bit_length() - 1
        state, total = self._power(index, piece, rows, state, level)
        count ^= 1 << level
        while count:
            level = count.bit_length() - 1
            state, extra = self._power(index, piece, rows, state, level)
            total = self.join(total, extra)
            count ^= 1 << level
        result = state, total
        if len(memo) == 32:
            memo.clear()
        memo[key] = result
        if self.spines > max(256, 2 * self.states):
            self.atoms.clear()
            self.spines = 0
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Trusted-input evaluator. The supplied fallback is unnecessary."""
    return _Index(items, scan, join, identity, width, states)
