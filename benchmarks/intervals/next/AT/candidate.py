"""Ordered interval reductions with batched repair of affected subtrees."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Index:
    __slots__ = ("data", "scan", "join", "identity", "width", "single", "leaves",
                 "nodes", "marks", "dirty", "recent", "edges", "jumps")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.single = states == 1
        blocks = (len(items) + width - 1) // width
        self.leaves = 1 << (max(1, blocks) - 1).bit_length()
        self.clear()

    def clear(self):
        self.nodes = None
        self.marks = None
        self.dirty = []
        self.recent = {}
        self.edges = {}
        self.jumps = {}

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            self.data = data = list(data)
        marks = self.marks
        if marks is None and (self.nodes is not None or self.recent):
            self.marks = marks = bytearray(2 * self.leaves)
        jumps, width, origin = self.jumps, self.width, self.leaves
        pending, edges = self.dirty, self.edges
        for i, item in edits:
            if data[i] is item:
                continue
            data[i] = item
            if jumps:
                jumps.pop(i, None)
            if marks is not None:
                leaf = origin + i // width
                if not marks[leaf]:
                    marks[leaf] = 1
                    pending.append(leaf)
                    if edges:
                        edges.pop(leaf, None)
                        edges.pop(-leaf, None)

    def _repair(self, left, right):
        """Consume one wave per level, starting at the changed leaves."""
        marks, pending, tree = self.marks, self.dirty, self.nodes
        width, origin = self.width, self.leaves
        if self.recent:
            # Only discard exact answers whose block spans intersect a write.
            sparse = sorted(pending) if len(pending) <= 128 else None
            for key in tuple(self.recent):
                a = origin + key[0] // width
                b = origin + (key[1] - 1) // width + 1
                if sparse is None:
                    affected = marks.find(1, a, b) >= 0
                else:
                    j = bisect_left(sparse, a)
                    affected = j < len(sparse) and sparse[j] < b
                if affected:
                    del self.recent[key]
        self.dirty = []
        if tree is None:
            for i in pending:
                marks[i] = 0
            return
        single, join, data, scan = self.single, self.join, self.data, self.scan
        while pending:
            parents = []
            for i in pending:
                marks[i] = 0
                old = tree[i]
                if old is None:
                    continue
                if single and left <= i < right:
                    if i >= origin:
                        offset = (i - origin) * width
                        pair = scan(tuple(data[offset:offset + width]), offset, 0)
                    else:
                        a, b = tree[2 * i], tree[2 * i + 1]
                        pair = a if b is None else (0, join(a[1], b[1]))
                    # Same opaque value and the only legal state is zero.
                    if pair[1] is old[1]:
                        continue
                    tree[i] = pair
                else:
                    # Partial coverage or unknown entering state. Defer work.
                    tree[i] = None
                parent = i >> 1
                if parent and tree[parent] is not None and not marks[parent]:
                    marks[parent] = 1
                    parents.append(parent)
            # Only parents fully covered on both sides can be refreshed.
            left, right = (left + 1) >> 1, right >> 1
            pending = parents

    def _node(self, i, state):
        tree = self.nodes
        cell = tree[i]
        if cell is not None:
            if self.single:
                return cell
            hit = cell.get(state)
            if hit is not None:
                return hit
        if i >= self.leaves:
            a = (i - self.leaves) * self.width
            if a >= len(self.data):
                return None
            pair = self.scan(tuple(self.data[a:a + self.width]), a, state)
        else:
            a = self._node(2 * i, state)
            if a is None:
                return None
            b = self._node(2 * i + 1, a[0])
            pair = a if b is None else (b[0], self.join(a[1], b[1]))
        if self.single:
            tree[i] = pair
        elif cell is None:
            tree[i] = {state: pair}
        else:
            if len(cell) >= 16:
                cell.clear()
            cell[state] = pair
        return pair

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        width = self.width
        n = len(self.data)
        full = lo == 0 and hi == n
        indexed = hi - lo >= 2 * width
        origin = self.leaves
        if self.dirty and len(self.dirty) * width >= n:
            # Every real block has a write. Use one scan and defer rebuilding.
            self.nodes = self.marks = None
            self.dirty = []
            self.recent.clear()
            indexed = False
        if full and indexed:
            left, right = origin, 2 * origin
        elif indexed:
            left = origin + (lo + width - 1) // width
            right = origin + ((hi + width - 1) // width if hi == n
                              else hi // width)
        else:
            left = right = 0
        if self.dirty:
            try:
                self._repair(left, right)
            except BaseException:
                self.clear()
                raise
        if full and indexed and self.nodes is not None:
            return self._node(1, state)
        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is None:
            if full and indexed:
                self.nodes = [None] * (2 * origin)
                return self._node(1, state)
            if indexed:
                answer = self._range(lo, hi, state, left, right)
            else:
                answer = self.scan(tuple(self.data[lo:hi]), lo, state)
            if len(self.recent) >= 128:
                self.recent.clear()
            self.recent[key] = answer
        return answer

    def _edge(self, slot, start, stop, state):
        # One suffix and one prefix per block. A changed interior can
        # deliver a different entering state to an untouched right edge.
        entry = self.edges.get(slot)
        if entry is not None:
            a, b, incoming, pair = entry
            if start == a and stop == b and incoming == state:
                return pair
        pair = self.scan(tuple(self.data[start:stop]), start, state)
        self.edges[slot] = start, stop, state, pair
        return pair

    def _range(self, lo, hi, state, left, right):
        if self.nodes is None:
            self.nodes = [None] * (2 * self.leaves)
        begin = (left - self.leaves) * self.width
        end = (right - self.leaves) * self.width
        prefix_slot = -right
        if lo < begin:
            state, value = self._edge(left - 1, lo, begin, state)
        # Peel maximal subtrees from both boundaries. The right stack must
        # unwind in reverse order even when the state space is a singleton.
        front, back = [], []
        while left < right:
            if left & 1:
                front.append(left)
                left += 1
            if right & 1:
                right -= 1
                back.append(right)
            left >>= 1
            right >>= 1
        front.extend(reversed(back))
        if lo == begin:
            state, value = self._node(front.pop(0), state)
        for i in front:
            state, part = self._node(i, state)
            value = self.join(value, part)
        if end < hi:
            state, part = self._edge(prefix_slot, end, hi, state)
            value = self.join(value, part)
        return state, value

    def _column(self, i, columns, state, level):
        """Fill only the jump lengths actually needed from this state."""
        powers = columns.get(state)
        if powers is None:
            powers = columns[state] = [self.scan((self.data[i],), i, state)]
        while len(powers) <= level:
            mid, left = powers[-1]
            k = len(powers) - 1
            other = columns.get(mid)
            if other is None or len(other) <= k:
                other = self._column(i, columns, mid, k)
            end, right = other[k]
            powers.append((end, self.join(left, right)))
        return powers

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        entry = self.jumps.get(index)
        if entry is None:
            if len(self.jumps) >= 128:
                self.jumps.clear()
            entry = self.jumps[index] = ({}, {})
        columns, exact = entry
        key = state, count
        hit = exact.get(key)
        if hit is not None:
            return hit
        level = count.bit_length() - 1
        state, value = self._column(index, columns, state, level)[level]
        count -= 1 << level
        while count:
            level = count.bit_length() - 1
            state, part = self._column(index, columns, state, level)[level]
            value = self.join(value, part)
            count -= 1 << level
        if len(exact) >= 64:
            exact.clear()
        answer = state, value
        exact[key] = answer
        return answer
