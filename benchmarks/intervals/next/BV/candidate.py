"""Flat summaries of adjacent blocks and finite orbits of repeated items."""


class _Blocks:
    """A stateless heap. Slots hold contributions directly, including None."""

    __slots__ = ("base", "stop", "cells", "spans", "todo", "marked", "size", "hole")

    def __init__(self, data, width, scan, join):
        count = (len(data) + width - 1) // width
        base = self.base = 1 << (count - 1).bit_length()
        self.stop = base + count
        self.hole = object()
        cells = self.cells = [self.hole] * (2 * base)
        for i, lo in enumerate(range(0, len(data), width), base):
            cells[i] = scan(tuple(data[lo:lo + width]), lo, 0)[1]
        # Carry an unpaired final child up without calling join on padding.
        first = base
        while first > 1:
            stop = first + count
            for i in range(first, stop - 1, 2):
                cells[i >> 1] = join(cells[i], cells[i + 1])
            if count & 1:
                cells[(stop - 1) >> 1] = cells[stop - 1]
            count = (count + 1) >> 1
            first >>= 1
        self.spans = [None] * base if type(data) is tuple else None
        self.todo = self.marked = None
        self.size = 0

    def mark(self, block):
        if self.marked is None:
            self.spans = None
            self.marked = bytearray(2 * self.base)
            self.todo = [0] * (2 * self.base)
        i = self.base + block
        if not self.marked[i]:
            self.marked[i] = 1
            self.todo[self.size] = i
            self.size += 1

    def repair(self, data, width, scan, join):
        # All dirty leaves precede their parents. No per-update set or stack.
        todo, marked, cells = self.todo, self.marked, self.cells
        base, end = self.base, self.size
        pos = 0
        while pos < end:
            i = todo[pos]
            pos += 1
            marked[i] = 0
            if i >= base:
                lo = (i - base) * width
                new = scan(tuple(data[lo:lo + width]), lo, 0)[1]
            else:
                j = 2 * i
                right = cells[j + 1]
                new = cells[j] if right is self.hole else join(cells[j], right)
            if cells[i] is new:
                continue
            cells[i] = new
            parent = i >> 1
            if parent and not marked[parent]:
                marked[parent] = 1
                todo[end] = parent
                end += 1
        self.size = 0

    def interval(self, first, stop, join):
        """Reduce a nonempty range of complete leaves."""
        cells = self.cells
        a = self.base + first
        b = self.base + stop - 1
        if a == b:
            return cells[a]
        depth = (a ^ b).bit_length()
        node = a >> depth
        length = 1 << depth
        if b - a + 1 == length:
            return cells[node]

        # A read-only split earns a disjoint suffix/prefix row through reuse.
        spans = self.spans
        if spans is not None:
            row = spans[node]
            left = node << depth
            if type(row) is list:
                return join(row[a - left], row[b - left])
            debt = length if row is None else row
            if debt <= depth:
                row = cells[left:min(left + length, self.stop)]
                half = length >> 1
                for j in range(half - 2, -1, -1):
                    row[j] = join(row[j], row[j + 1])
                for j in range(half + 1, len(row)):
                    row[j] = join(row[j - 1], row[j])
                spans[node] = row
                return join(row[a - left], row[b - left])
            spans[node] = debt - depth

        # Consume disjoint pieces from both ends. The list itself is a
        # private sentinel, so no distinguished contribution is needed.
        left = right = cells
        while a <= b:
            if a & 1:
                left = cells[a] if left is cells else join(left, cells[a])
                a += 1
            if not b & 1:
                right = cells[b] if right is cells else join(cells[b], right)
                b -= 1
            a >>= 1
            b >>= 1
        if left is cells:
            return right
        return left if right is cells else join(left, right)


class _Walk:
    """One starting state, with a finite path and optional periodic tail."""

    __slots__ = ("path", "seen", "start", "cycle", "powers", "last_n", "last")

    def __init__(self, state, identity):
        self.path = [(state, identity)]
        self.seen = {state: 0}
        self.last_n = 0

    def at(self, count, atom, index, scan, join):
        path = self.path
        if count < len(path):
            return path[count]
        if count == self.last_n:
            return self.last
        if self.seen is not None:
            edges = atom.edges
            q, value = path[-1]
            while len(path) <= count:
                pair = edges.get(q)
                if pair is None:
                    pair = edges[q] = scan(atom.piece, index, q)
                    atom.used += 1
                q, delta = pair
                if len(path) == 1:
                    value = delta
                    path.append(pair)
                else:
                    value = join(value, delta)
                    path.append((q, value))
                atom.used += 1
                start = self.seen.get(q)
                if start is None:
                    self.seen[q] = len(path) - 1
                    continue
                # The tail cannot be subtracted from an opaque prefix.
                # Rebuild the cycle's prefixes from the already known edges.
                self.start = start
                self.seen = None
                cycle = path
                if start:
                    cycle = [path[start], edges[q]]
                    q, value = cycle[-1]
                    for _ in range(len(path) - start - 2):
                        q, delta = edges[q]
                        value = join(value, delta)
                        cycle.append((q, value))
                    atom.used += len(cycle)
                self.cycle = cycle
                self.powers = [cycle[-1][1]]
                atom.used += 1
                break
            if count < len(path):
                return path[count]

        cycle = self.cycle
        turns, extra = divmod(count - self.start, len(cycle) - 1)
        powers = self.powers
        bit = turns.bit_length() - 1
        while len(powers) <= bit:
            value = powers[-1]
            powers.append(join(value, value))
            atom.used += 1
        value = powers[bit]
        turns -= 1 << bit
        while turns:
            bit = turns.bit_length() - 1
            value = join(value, powers[bit])
            turns -= 1 << bit
        if self.start:
            value = join(path[self.start][1], value)
        if extra:
            value = join(value, cycle[extra][1])
        self.last_n = count
        self.last = cycle[extra][0], value
        return self.last


class _Atom:
    __slots__ = ("piece", "edges", "walks", "used")

    def __init__(self, item):
        self.piece = (item,)
        self.edges = {}
        self.walks = {}
        self.used = 1


class _Engine:
    __slots__ = ("base", "fallback", "data", "n", "scan", "join", "zero",
                 "width", "states", "tree", "credit", "recent", "whole",
                 "atoms", "used", "limit")

    def __init__(self, base, items, scan, join, identity, width, states):
        self.base = base
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.zero = scan, join, identity
        self.width, self.states = width, states
        self.limit = max(4096, 4 * states, 4 * self.n)
        self.clear()

    def clear(self):
        self.recent = {}
        self.atoms = {}
        self.used = 0
        self.credit = self.n
        self.tree = self.whole = self.fallback = None

    def replace(self, edits):
        if not edits:
            return
        data, tree, atoms = self.data, self.tree, self.atoms
        changed = False
        for index, new in edits:
            if data[index] is new:
                continue
            if type(data) is tuple:
                self.data = data = list(data)
            data[index] = new
            changed = True
            if tree is not None:
                tree.mark(index // self.width)
            if atoms:
                old = atoms.pop(index, None)
                if old is not None:
                    self.used -= old.used
        if changed:
            self.whole = None
            self.recent.clear()
            if self.fallback is not None:
                self.fallback.replace(edits)

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        atom = self.atoms.get(index)
        if atom is None:
            atom = self.atoms[index] = _Atom(self.data[index])
            self.used += 1
        before = atom.used
        if count == 1:
            result = atom.edges.get(state)
            if result is None:
                result = atom.edges[state] = self.scan(atom.piece, index, state)
                atom.used += 1
        else:
            walk = atom.walks.get(state)
            if walk is None:
                walk = atom.walks[state] = _Walk(state, self.zero)
                atom.used += 1
            result = walk.at(count, atom, index, self.scan, self.join)
        if atom.used != before:
            self.used += atom.used - before
            if self.used > self.limit:
                self.atoms.clear()
                self.used = 0
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.zero
        if self.states > 1 and hi - lo >= 2 * self.width:
            # A stateful interval needs a summary per incoming state.
            # Delegate only those ranges, and never allocate this on repeat.
            if self.fallback is None:
                self.fallback = self.base(tuple(self.data), self.scan, self.join,
                                          self.zero, width=self.width, states=self.states)
            return self.fallback.query(lo, hi, state)
        if not lo and hi == self.n and self.states == 1:
            if self.whole is None:
                if hi < 2 * self.width or (self.credit > 0 and type(self.data) is tuple):
                    self.whole = self.scan(tuple(self.data), 0, 0)
                else:
                    self.whole = self._indexed(0, hi)
                self.credit = 0
            return self.whole
        key = (lo * (self.n + 1) + hi) * self.states + state
        recent = self.recent
        result = recent.get(key)
        if result is not None:
            return result
        long = hi - lo >= 2 * self.width
        if not long or self.credit > 0:
            if long:
                self.credit -= hi - lo
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        else:
            result = self._indexed(lo, hi)
        if len(recent) >= 256:
            recent.clear()
        recent[key] = result
        return result

    def _indexed(self, lo, hi):
        tree = self.tree
        data, width, scan, join = self.data, self.width, self.scan, self.join
        if tree is None:
            tree = self.tree = _Blocks(data, width, scan, join)
        elif tree.size:
            tree.repair(data, width, scan, join)
        if not lo and hi == self.n:
            return 0, tree.cells[1]
        first = (lo + width - 1) // width
        stop = (hi + width - 1) // width if hi == self.n else hi // width
        result = tree.interval(first, stop, join)
        a, b = first * width, stop * width
        if lo < a:
            result = join(scan(tuple(data[lo:a]), lo, 0)[1], result)
        if b < hi:
            result = join(result, scan(tuple(data[b:hi]), b, 0)[1])
        return 0, result


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Build an independent evaluator for trusted valid operations."""
    return _Engine(base, items, scan, join, identity, width, states)
