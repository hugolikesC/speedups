"""Online interval admission by overlapping demand and generic orbit reuse."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.stateless = states == 1
        self.blocks = (len(items) + width - 1) // width
        self.root_span = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.replies = {}
        self.nodes = {}
        self.previous = self.older = self.hot = None
        self.last_block = self.flanks = None
        self.pinned = False
        self.atoms = {}

    def _node(self, key, first, span, state):
        # Keep only the latest entering state and pair for each heap position.
        hit = self.nodes.get(key)
        if hit is not None and hit[0] == state:
            return hit[1]
        if span == 1:
            lo = first * self.width
            result = self.scan(tuple(self.data[lo:lo+self.width]), lo, state)
        else:
            half = span >> 1
            result = self._node(key*2, first, half, state)
            if first + half < self.blocks:
                end, value = self._node(key*2+1, first+half, half, result[0])
                result = end, self.join(result[1], value)
        self.nodes[key] = state, result
        return result

    def _range(self, lo, hi, state, first, stop):
        # The unindexed fringe on either side is one direct scan.
        edge = first * self.width
        have = lo < edge
        if have:
            state, total = self.scan(tuple(self.data[lo:edge]), lo, state)

        # A suffix ending at the last block can use a clipped subtree.
        ceiling = self.root_span if stop == self.blocks else stop
        while first < stop:
            level = (ceiling - first).bit_length() - 1
            if first:
                level = min(level, (first & -first).bit_length() - 1)
            state, value = self._node((self.root_span + first) >> level,
                                      first, 1 << level, state)
            total = self.join(total, value) if have else value
            have = True
            first += 1 << level

        edge = stop * self.width
        if edge < hi:
            state, value = self.scan(tuple(self.data[edge:hi]), edge, state)
            total = self.join(total, value)
        return state, total

    def _refresh(self):
        # Successive edits in one block. Cache just its two unchanged sides.
        k = self.last_block
        a, b = k*self.width, min((k+1)*self.width, len(self.data))
        if self.flanks is None:
            left = right = self.identity
            if a:
                left = (self._range(0, a, 0, 0, k) if self.nodes else
                        self.scan(tuple(self.data[:a]), 0, 0))[1]
            if b < len(self.data):
                right = (self._range(b, len(self.data), 0, k+1, self.blocks)
                         if self.nodes else self.scan(tuple(self.data[b:]), b, 0))[1]
            self.flanks = left, right
        result = self.scan(tuple(self.data[a:b]), a, 0)[1]
        if a:
            result = self.join(self.flanks[0], result)
        if b < len(self.data):
            result = self.join(result, self.flanks[1])
        return 0, result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        result = self.replies.get(key)
        if result is not None:
            return result

        w = self.width
        first = (lo + w - 1) // w
        stop = self.blocks if hi == len(self.data) else hi // w
        if (self.pinned and lo == 0 and hi == len(self.data)
                and self.previous == (0, self.blocks, 0)):
            result = self._refresh()
        elif stop - first >= 2:
            # A cold miss earns evidence only for the blocks it actually spans.
            left = right = 0
            for area in (self.hot, self.previous, self.older):
                if area is not None and area[2] == state:
                    if area[0] <= first and stop <= area[1]:
                        left, right = first, stop
                        break
                    a = max(first, area[0])
                    b = min(stop, area[1])
                    if b - a > right - left:
                        left, right = a, b
            self.older = self.previous
            self.previous = first, stop, state
            if right - left >= 2 and 2 * (right - left) >= stop - first:
                result = self._range(lo, hi, state, left, right)
                old = self.hot
                if (old is not None and old[2] == state
                        and left <= old[1] and old[0] <= right):
                    left, right = min(left, old[0]), max(right, old[1])
                self.hot = left, right, state
        if result is None:
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        if len(self.replies) >= 128:
            self.replies.clear()
        self.replies[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            self.data = data = list(data)
        dirty = set()
        for pos, value in edits:
            if data[pos] is value:
                continue
            data[pos] = value
            self.atoms.pop(pos, None)
            dirty.add(pos // self.width)
        if not dirty:
            return

        self.replies.clear()
        if 3 * len(dirty) >= self.blocks:
            self.nodes.clear()
            self.previous = self.older = self.hot = None
            self.last_block = self.flanks = None
            self.pinned = False
            return

        if self.stateless:
            block = next(iter(dirty)) if len(dirty) == 1 else None
            self.pinned = block is not None and block == self.last_block
            self.last_block = block
            if not self.pinned:
                self.flanks = None

        # Forget local evidence too if a narrow working set just turned over.
        self.previous = _survivor(self.previous, dirty)
        self.older = _survivor(self.older, dirty)
        self.hot = _survivor(self.hot, dirty)
        nodes = self.nodes
        if nodes:
            for block in dirty:
                key = self.root_span + block
                while key and nodes.pop(key, None) is not None:
                    key >>= 1

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            self.atoms[index] = atom = ({}, {})
        steps, paths = atom
        step = steps.get(state)
        if step is None:
            steps[state] = step = self.scan((self.data[index],), index, state)
        if count == 1:
            return step

        path = paths.get(state)
        if path is None:
            # Short isolated runs do not justify a prefix index.
            if count <= 4:
                end, total = step
                for _ in range(1, count):
                    pair = steps.get(end)
                    if pair is None:
                        steps[end] = pair = self.scan((self.data[index],), index, end)
                    end, value = pair
                    total = self.join(total, value)
                return end, total
            if len(paths) >= 16:
                paths.clear()
            paths[state] = path = _Path(state, self.identity)
        return path.answer(self, steps, index, count)


def _survivor(area, dirty):
    if area is not None:
        lo, hi, _ = area
        if (3 * len(dirty) >= hi - lo
                and 3 * sum(lo <= i < hi for i in dirty) >= hi - lo):
            return None
    return area


class _Path:
    """One deterministic trajectory, expanded only to actual demand."""

    __slots__ = ("prefix", "seen", "start", "cycle", "powers", "last", "reply",
                 "rounds", "whole")

    def __init__(self, state, identity):
        self.prefix = [(state, identity)]
        self.seen = {state: 0}
        self.last = 0

    def answer(self, engine, steps, index, count):
        prefix = self.prefix
        if count < len(prefix):
            return prefix[count]
        if count == self.last:
            return self.reply
        join = engine.join
        if self.seen is not None:
            end, total = prefix[-1]
            while len(prefix) <= count:
                pair = steps.get(end)
                if pair is None:
                    steps[end] = pair = engine.scan((engine.data[index],), index, end)
                end, value = pair
                total = value if len(prefix) == 1 else join(total, value)
                prefix.append((end, total))
                origin = self.seen.get(end)
                if origin is not None:
                    # Never subtract a prefix. Fold the cycle from identity.
                    self.start = origin
                    if origin == 0:
                        self.cycle = prefix
                    else:
                        cycle = [(end, engine.identity)]
                        for _ in range(len(prefix)-1-origin):
                            q, part = cycle[-1]
                            dest, v = steps[q]
                            cycle.append((dest, join(part, v)))
                        self.cycle = cycle
                    self.powers = [self.cycle[-1][1]]
                    self.seen = None
                    break
                self.seen[end] = len(prefix) - 1
            if count < len(prefix):
                return prefix[count]

        cycles, tail = divmod(count - self.start, len(self.cycle) - 1)
        # Reuse an earlier complete-cycle prefix only when fewer joins remain.
        remaining = cycles
        total = prefix[self.start][1]
        if self.last and cycles >= self.rounds:
            delta = cycles - self.rounds
            if delta.bit_count() < cycles.bit_count():
                total, remaining = self.whole, delta
        powers = self.powers
        while len(powers) < remaining.bit_length():
            powers.append(join(powers[-1], powers[-1]))
        while remaining:
            bit = remaining & -remaining
            total = join(total, powers[bit.bit_length()-1])
            remaining -= bit
        self.rounds, self.whole = cycles, total
        end, value = self.cycle[tail]
        if tail:
            total = join(total, value)
        self.last = count
        self.reply = end, total
        return self.reply
