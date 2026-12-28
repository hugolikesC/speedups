"""Ordered interval folds with reusable gaps between recurring edit windows."""


class _Orbit:
    """Prefixes for one starting state, then a cycle and its powers."""

    __slots__ = ("seen", "prefix", "cycle", "powers", "start")

    def __init__(self, state, identity):
        self.seen = {state: 0}
        self.prefix = [(state, identity)]
        self.cycle = None
        self.powers = []

    def evaluate(self, count, edges, data, index, scan, join):
        prefix = self.prefix
        while len(prefix) <= count and self.cycle is None:
            state, value = prefix[-1]
            edge = edges.get(state)
            if edge is None:
                edge = scan((data[index],), index, state)
                edges[state] = edge
            dest, part = edge
            prefix.append(edge if len(prefix) == 1 else (dest, join(value, part)))
            if dest in self.seen:
                self.start = self.seen[dest]
                self.seen = None
                # Rebuild from the cycle entry. No inverse for the head
                # contribution is available.
                if self.start == 0:
                    self.cycle = prefix
                else:
                    cycle = [(dest, prefix[0][1])]
                    for j in range(self.start, len(prefix) - 1):
                        out, item = edges[prefix[j][0]]
                        cycle.append((out, join(cycle[-1][1], item)))
                    self.cycle = cycle
                self.powers.append(self.cycle[-1][1])
            else:
                self.seen[dest] = len(prefix) - 1
        if count < len(prefix):
            return prefix[count]

        turns, tail = divmod(count - self.start, len(self.cycle) - 1)
        powers = self.powers
        level = turns.bit_length() - 1
        while len(powers) <= level:
            powers.append(join(powers[-1], powers[-1]))
        value = powers[level]
        turns ^= 1 << level
        while turns:
            level = turns.bit_length() - 1
            value = join(value, powers[level])
            turns ^= 1 << level
        if self.start:
            value = join(prefix[self.start][1], value)
        dest, rest = self.cycle[tail]
        if tail:
            value = join(value, rest)
        return dest, value


class _Intervals:
    def __init__(self, items, scan, join, identity, width):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << (max(1, self.blocks) - 1).bit_length()
        self.clear()

    def clear(self):
        self.nodes = {}
        self.answers = {}
        self.atoms = {}
        self.previous = ()
        self.windows = ()
        self.parts = None
        self.dense = False

    def _raw(self, lo, hi, state):
        if hi == lo + 1:
            return self.scan((self.data[lo],), lo, state)
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _node(self, i, state):
        # A single incoming-state entry per node bounds storage. Node i
        # spans a dyadic group of blocks, clipped at the array's end.
        slot = self.nodes.get(i)
        if slot is not None and slot[0] == state:
            return slot[1]
        if i >= self.base:
            lo = (i - self.base) * self.width
            result = self._raw(lo, lo + self.width, state)
        else:
            result = self._node(2 * i, state)
            right = 2 * i + 1
            shift = self.base.bit_length() - right.bit_length()
            if right << shift < self.base + self.blocks:
                end, value = self._node(right, result[0])
                result = end, self.join(result[1], value)
        self.nodes[i] = state, result
        return result

    def _range(self, lo, hi, state):
        w = self.width
        if hi - lo <= 2 * w:
            return self._raw(lo, hi, state)
        if lo == 0 and hi == self.n:
            return self._node(1, state)

        # Peel blocks from both ends. Right pieces cannot be scanned
        # until all incoming states to their left have been determined.
        first = (lo + w - 1) // w
        stop = hi // w
        result = None
        if first * w > lo:
            result = self._raw(lo, first * w, state)
            state = result[0]
        a, b = self.base + first, self.base + stop
        right = []
        while a < b:
            if a & 1:
                state, item = self._node(a, state)
                result = (state, item if result is None else self.join(result[1], item))
                a += 1
            if b & 1:
                b -= 1
                right.append(b)
            a >>= 1
            b >>= 1
        while right:
            state, item = self._node(right.pop(), state)
            result = (state, item if result is None else self.join(result[1], item))
        if stop * w < hi:
            state, item = self._raw(stop * w, hi, state)
            result = state, self.join(result[1], item)
        return result

    def _whole(self, state):
        result = None
        for part in self.parts:
            lo, hi, pinned, saved = part
            if not pinned:
                pair = self._raw(lo, hi, state)
            elif saved is not None and saved[0] == state:
                pair = saved[1]
            else:
                pair = self._range(lo, hi, state)
                part[3] = state, pair
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        found = self.answers.get(key)
        if found is not None:
            return found
        if lo == 0 and hi == self.n and self.dense:
            result = self._raw(lo, hi, state)
        elif self.parts is not None and lo == 0 and hi == self.n:
            result = self._whole(state)
        else:
            result = self._range(lo, hi, state)
        if len(self.answers) >= 64:
            self.answers.clear()
        self.answers[key] = result
        return result

    def _locality(self, dirty):
        if len(dirty) > 2 or self.blocks < 5:
            self.previous = self.windows = ()
            self.parts = None
            return
        now = tuple(dirty[b] for b in sorted(dirty))
        if self.windows and all(any(l <= a and b <= r for l, r in self.windows)
                                for a, b in now):
            return
        old, self.previous = self.previous, now
        self.windows = ()
        self.parts = None
        if len(old) != len(now):
            return
        w = self.width
        windows = []
        for prior, current in zip(old, now):
            block = current[0] // w
            if prior[0] // w != block:
                return
            # Stationary edits use the exact span. For motion inside a
            # block leave the block open, so its edges remain stable.
            if prior == current:
                windows.append(current)
            else:
                windows.append((block * w, min(self.n, (block + 1) * w)))
        self.windows = tuple(windows)
        parts = []
        start = 0
        for lo, hi in windows:
            if start < lo:
                parts.append([start, lo, True, None])
            parts.append([lo, hi, False, None])
            start = hi
        if start < self.n:
            parts.append([start, self.n, True, None])
        self.parts = parts

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = {}
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            self.data[pos] = item
            if self.atoms:
                self.atoms.pop(pos, None)
            block = pos // self.width
            span = dirty.get(block)
            if span is None:
                dirty[block] = pos, pos + 1
            elif pos < span[0]:
                dirty[block] = pos, span[1]
            elif pos >= span[1]:
                dirty[block] = span[0], pos + 1
        if not dirty:
            return
        self.answers.clear()
        self.dense = len(dirty) * 2 >= self.blocks
        if self.dense:
            self.nodes.clear()
        else:
            for block in dirty:
                i = self.base + block
                while self.nodes.pop(i, None) is not None:
                    i >>= 1
        self._locality(dirty)

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        slot = self.atoms.get(index)
        if slot is None:
            if len(self.atoms) == 32:
                self.atoms.pop(next(iter(self.atoms)))
            slot = {}, {}, {}
            self.atoms[index] = slot
        edges, paths, recent = slot
        if count == 1:
            pair = edges.get(state)
            if pair is None:
                pair = self.scan((self.data[index],), index, state)
                edges[state] = pair
            return pair
        key = state, count
        result = recent.get(key)
        if result is not None:
            return result
        path = paths.get(state)
        if path is None:
            if len(paths) == 4:
                paths.pop(next(iter(paths)))
            path = _Orbit(state, self.identity)
            paths[state] = path
        result = path.evaluate(count, edges, self.data, index, self.scan, self.join)
        if len(recent) == 32:
            recent.clear()
        recent[key] = result
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Intervals(items, scan, join, identity, width)
