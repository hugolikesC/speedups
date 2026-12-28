"""Demand-admitted interval folds and finite-state walks for repeated atoms."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Walk:
    """One starting state at one index. Extend only through the first cycle."""

    __slots__ = ("prefix", "seen", "entry", "cycle", "powers", "last", "answer")

    def __init__(self, state, identity):
        self.prefix = [(state, identity)]
        self.seen = {state: 0}
        self.last = 0

    def run(self, count, index, piece, steps, scan, join):
        if count == self.last:
            return self.answer
        path = self.prefix
        if count < len(path):
            return path[count]
        if self.seen is not None:
            state, total = path[-1]
            while len(path) <= count:
                edge = steps.get(state)
                if edge is None:
                    steps[state] = edge = scan(piece, index, state)
                state = edge[0]
                total = edge[1] if len(path) == 1 else join(total, edge[1])
                path.append((state, total))
                first = self.seen.get(state)
                if first is None:
                    self.seen[state] = len(path) - 1
                    continue

                # A transient cannot be subtracted from an opaque prefix.
                # Fold the cycle from its own start using the saved edges.
                self.entry = first
                if first:
                    cycle = [(state, path[0][1])]
                    for i in range(first, len(path) - 1):
                        edge = steps[path[i][0]]
                        value = edge[1] if i == first else join(cycle[-1][1], edge[1])
                        cycle.append((edge[0], value))
                else:
                    cycle = path
                self.cycle = cycle
                self.powers = [cycle[-1][1]]
                self.seen = None
                break
            if count < len(path):
                return path[count]

        laps, rest = divmod(count - self.entry, len(self.cycle) - 1)
        powers = self.powers
        top = laps.bit_length() - 1
        while len(powers) <= top:
            v = powers[-1]
            powers.append(join(v, v))
        total = powers[top]
        laps -= 1 << top
        while laps:
            bit = laps.bit_length() - 1
            total = join(total, powers[bit])
            laps -= 1 << bit
        if self.entry:
            total = join(path[self.entry][1], total)
        end, tail = self.cycle[rest]
        if rest:
            total = join(total, tail)
        self.last = count
        self.answer = end, total
        return self.answer


class _Engine:
    __slots__ = ("items", "scan", "join", "unit", "w", "stateless", "n",
                 "blocks", "base", "tree", "incoming", "ends", "credit", "stable",
                 "whole", "whole_state", "recent", "arms", "symbols", "__weakref__")

    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.scan = scan
        self.join = join
        self.unit = identity
        self.w = width
        self.stateless = states == 1
        self.n = len(items)
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.tree = self.incoming = self.ends = self.whole = None
        self.credit = self.stable = self.whole_state = 0
        self.recent = {}
        self.arms = {}
        self.symbols = {}

    def _read(self, lo, hi, state):
        data = self.items
        if lo == 0 and hi >= self.n:
            return self.scan(tuple(data), 0, state)
        return self.scan(tuple(data[lo:hi]), lo, state)

    def _node(self, node, start, size, state):
        # Store contributions directly. A zero tag is vacant even when the
        # contribution itself can legitimately be None.
        tags, ends = self.incoming, self.ends
        tag = state + 1
        if tags[node] == tag:
            return 0 if ends is None else ends[node]
        tree = self.tree
        if size == self.w:
            end, value = self._read(start, start + size, state)
        else:
            half = size // 2
            child = node * 2
            end = self._node(child, start, half, state)
            value = tree[child]
            if start + half < self.n:
                end = self._node(child + 1, start + half, half, end)
                value = self.join(value, tree[child + 1])
        tree[node] = value
        if ends is not None:
            ends[node] = end
        tags[node] = tag
        return end

    def _across(self, first, stop, mid):
        # Two outward-growing folds for a popular split, in original order.
        arms = self.arms.get(mid)
        if arms is None:
            self.arms[mid] = arms = ([self.unit], [self.unit])
        left, right = arms
        a, b = mid - first, stop - mid
        join, w = self.join, self.w
        while len(left) <= a:
            i = mid - len(left)
            self._node(self.base + i, i * w, w, 0)
            left.append(join(self.tree[self.base + i], left[-1]))
        while len(right) <= b:
            i = mid + len(right) - 1
            self._node(self.base + i, i * w, w, 0)
            right.append(join(right[-1], self.tree[self.base + i]))
        return join(left[a], right[b])

    def _indexed(self, lo, hi, state):
        w = self.w
        if lo == 0 and hi == self.n:
            end = self._node(1, 0, self.base * w, state)
            return end, self.tree[1]

        first = (lo + w - 1) // w
        stop = self.blocks if hi == self.n else hi // w
        have = lo < first * w
        if have:
            state, total = self._read(lo, first * w, state)
        if self.stateless and self.stable >= self.n and stop - first >= 4:
            bit = 1 << ((first ^ (stop - 1)).bit_length() - 1)
            # Give a split a second crossing before we build either arm.
            if bit * 4 >= self.base and bit <= 256:
                mid = (stop - 1) & -bit
                if mid in self.arms:
                    value = self._across(first, stop, mid)
                    total = self.join(total, value) if have else value
                    first, have = stop, True
                else:
                    self.arms[mid] = None

        while first < stop:
            size = 1 << ((stop - first).bit_length() - 1)
            if first:
                size = min(size, first & -first)
            node = (self.base + first) // size
            state = self._node(node, first * w, size * w, state)
            value = self.tree[node]
            total = self.join(total, value) if have else value
            first += size
            have = True
        if stop * w < hi:
            state, value = self._read(stop * w, hi, state)
            total = self.join(total, value)
        return state, total

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.unit
        if length == self.n:
            if self.whole is not None and state == self.whole_state:
                return self.whole
        elif length < 2 * self.w:
            return self.scan(tuple(self.items[lo:hi]), lo, state)
        else:
            key = lo, hi, state
            found = self.recent.get(key)
            if found is not None:
                return found
        if self.stable < self.n:
            self.stable += length
        if self.credit < self.n or length < 2 * self.w:
            # Pay only for the requested slice until cumulative long misses
            # have examined at least one array's worth of positions.
            self.credit = min(self.n, self.credit + length)
            pair = self._read(lo, hi, state)
        else:
            if self.tree is None:
                size = 2 * self.base
                self.tree = [None] * size
                if self.stateless:
                    self.incoming = bytearray(size)
                else:
                    self.incoming = [0] * size
                    self.ends = [0] * size
            pair = self._indexed(lo, hi, state)
        if length == self.n:
            self.whole, self.whole_state = pair, state
        else:
            if len(self.recent) == 32:
                self.recent.clear()
            self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        data, tree, tags = self.items, self.tree, self.incoming
        transitions, previous = 0, -1
        for i, item in edits:
            if data[i] is item:
                continue
            data[i] = item
            if self.symbols:
                self.symbols.pop(i, None)
            block = i // self.w
            if block == previous:
                continue
            previous = block
            transitions += 1
            if tree is not None:
                node = self.base + block
                while node and tags[node]:
                    tags[node] = 0
                    tree[node] = None
                    node //= 2
        if transitions:
            self.whole = None
            self.recent.clear()
            self.arms.clear()
            self.stable = 0
            # Block transitions are an upper bound on distinct touched blocks.
            if 3 * transitions >= self.blocks:
                self.tree = self.incoming = self.ends = None
                self.credit = 0

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        symbol = self.symbols.get(index)
        if symbol is None:
            piece = (self.items[index],)
            if count == 1:
                return self.scan(piece, index, state)
            if len(self.symbols) == 32:
                self.symbols.pop(next(iter(self.symbols)))
            self.symbols[index] = symbol = (piece, {}, {})
        piece, steps, walks = symbol
        if count < 8:
            edge = steps.get(state)
            if edge is None:
                steps[state] = edge = self.scan(piece, index, state)
            if count == 1:
                return edge
            state, total = edge
            for _ in range(count - 1):
                edge = steps.get(state)
                if edge is None:
                    steps[state] = edge = self.scan(piece, index, state)
                state, total = edge[0], self.join(total, edge[1])
            return state, total
        walk = walks.get(state)
        if walk is None:
            if len(walks) == 8:
                walks.pop(next(iter(walks)))
            walks[state] = walk = _Walk(state, self.unit)
        return walk.run(count, index, piece, steps, self.scan, self.join)
