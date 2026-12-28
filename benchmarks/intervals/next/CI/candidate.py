"""Local interval admission, split-on-edit cells and finite-state repetition."""


class _Orbit:
    """One reached path. The last state may close a cycle into the path."""

    __slots__ = ("prefix", "seen", "edges", "loop", "tail", "powers")

    def __init__(self, state, identity):
        self.prefix = [(state, identity)]
        self.seen = {state: 0}
        self.edges = []
        self.loop = self.tail = None
        self.powers = []

    def answer(self, engine, index, count, steps):
        prefix = self.prefix
        join = engine.join
        while len(prefix) <= count and self.loop is None:
            q, total = prefix[-1]
            transition = steps.get(q)
            if transition is None:
                transition = engine.scan((engine.items[index],), index, q)
                steps[q] = transition
            r, value = transition
            combined = value if len(prefix) == 1 else join(total, value)
            self.edges.append(value)
            prefix.append((r, combined))
            engine.used += 1
            if r in self.seen:
                self.loop = self.seen[r]
            else:
                self.seen[r] = len(prefix) - 1

        if count < len(prefix):
            return prefix[count]

        # The path before the cycle cannot be subtracted from an opaque value.
        start = self.loop
        if self.tail is None:
            if start == 0:
                tail = prefix
            else:
                tail = [(prefix[start][0], engine.identity)]
                for i in range(start, len(self.edges)):
                    value = self.edges[i]
                    if i != start:
                        value = join(tail[-1][1], value)
                    tail.append((prefix[i + 1][0], value))
                engine.used += len(tail)
            self.tail = tail
            self.powers.append(tail[-1][1])

        cycles, remainder = divmod(count - start, len(self.tail) - 1)
        powers = self.powers
        top = cycles.bit_length() - 1
        if top >= len(powers):
            engine.used += top + 1 - len(powers)
        while len(powers) <= top:
            powers.append(join(powers[-1], powers[-1]))
        total = powers[top]
        if start:
            total = join(prefix[start][1], total)
        cycles ^= 1 << top
        while cycles:
            bit = cycles.bit_length() - 1
            total = join(total, powers[bit])
            cycles ^= 1 << bit
        if remainder:
            total = join(total, self.tail[remainder][1])
        return prefix[start + remainder][0], total


class _Engine:
    __slots__ = ("items", "scan", "join", "identity", "width", "n", "blocks",
                 "root_size", "cells", "recent", "warm", "older", "misses",
                 "actions", "used", "budget", "focus", "grain", "spread")

    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.n = len(items)
        self.blocks = (self.n + width - 1) // width
        height = max(0, self.blocks - 1).bit_length()
        self.root_size = 1 << height
        self.grain = width << (height // 2)
        self.budget = max(4096, 8 * states, 2 * self.n)
        self.clear()

    def clear(self):
        self.cells = {}
        self.focus = -1
        self.spread = 0
        self.recent = {}
        self.warm = set()
        self.older = set()
        self.misses = 0
        self.actions = {}
        self.used = 0

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.items[lo:hi]), lo, state)

    def _cell(self, node, lo, size, state, focus=-1, cap=0):
        # Absent means cold. None means an edit invalidated a real summary.
        record = self.cells.get(node, False)
        if record and record[0] == state:
            return record[1]
        if record is None:
            focus = self.focus
            cap = self.spread
        # On a localized edit, expose just the path to the changed leaf.
        # For moving edits, also split newly exposed siblings down to a
        # coarse intermediate scale. Already valid siblings are always reused.
        if size > self.width and (record is None or lo <= focus < lo + size
                                  or (cap and size > cap)):
            half = size >> 1
            answer = self._cell(2 * node, lo, half, state, focus, cap)
            mid = lo + half
            if mid < self.n:
                q, second = self._cell(2 * node + 1, mid, half, answer[0], focus, cap)
                answer = q, self.join(answer[1], second)
        else:
            answer = self._raw(lo, lo + size, state)
        self.cells[node] = state, answer
        return answer

    def _cover(self, lo, hi, state):
        w = self.width
        first = (lo + w - 1) // w
        stop = hi // w
        result = None
        if lo < first * w:
            result = self._raw(lo, first * w, state)
            state = result[0]
        while first < stop:
            size = 1 << ((stop - first).bit_length() - 1)
            if first:
                size = min(size, first & -first)
            node = (self.root_size + first) // size
            part = self._cell(node, first * w, size * w, state)
            state = part[0]
            result = part if result is None else (state, self.join(result[1], part[1]))
            first += size
        if stop * w < hi:
            q, value = self._raw(stop * w, hi, state)
            result = q, self.join(result[1], value)
        return result

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        if length == self.n:
            answer = self._cell(1, 0, self.root_size * self.width, state)
        elif length < 3 * self.width:
            answer = self._raw(lo, hi, state)
        else:
            # Same scale and start bin imply an overlap of at least half
            # the shorter interval. Two short generations age out old traffic.
            scale = length.bit_length() - 1
            region = state, scale, lo >> (scale - 1)
            hot = region in self.warm or region in self.older
            self.warm.add(region)
            self.misses += 1
            if self.misses == 16:
                self.older, self.warm = self.warm, set()
                self.misses = 0
            if hot:
                answer = self._cover(lo, hi, state)
            else:
                answer = self._raw(lo, hi, state)
        if len(self.recent) >= 128:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        entry = self.actions.get(index)
        if entry is None:
            entry = {}, {}
            self.actions[index] = entry
        steps, paths = entry
        if count == 1:
            answer = steps.get(state)
            if answer is None:
                answer = self.scan((self.items[index],), index, state)
                steps[state] = answer
                self.used += 1
        else:
            key = ~index, count, state
            answer = self.recent.get(key)
            if answer is not None:
                return answer
            orbit = paths.get(state)
            if orbit is None:
                orbit = _Orbit(state, self.identity)
                paths[state] = orbit
                self.used += 2
            answer = orbit.answer(self, index, count, steps)
            if len(self.recent) >= 128:
                self.recent.clear()
            self.recent[key] = answer
        if self.used > self.budget:
            self.actions.clear()
            self.used = 0
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        data = self.items
        dirty = set()
        for pos, value in edits:
            if data[pos] is value:
                continue
            data[pos] = value
            focus = pos
            dirty.add(self.root_size + pos // self.width)
            if self.actions:
                self.actions.pop(pos, None)
        if not dirty:
            return
        self.recent.clear()
        moved = self.focus >= 0 and self.focus // self.width != focus // self.width
        self.spread = self.grain if moved or len(dirty) > 1 else 0
        self.focus = focus if len(dirty) == 1 else -1
        cells = self.cells
        if not cells:
            return
        if 2 * len(dirty) >= self.blocks:
            cells.clear()
            return
        # Include even absent nodes on the route to an earlier coarse scan.
        while len(dirty) > 1:
            for node in dirty:
                if node in cells:
                    cells[node] = None
            dirty = {node >> 1 for node in dirty}
        node = dirty.pop()
        while node:
            if node in cells:
                cells[node] = None
            node >>= 1


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
