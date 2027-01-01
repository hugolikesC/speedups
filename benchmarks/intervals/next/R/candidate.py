"""Ordered interval folds with shared cycle products for long repetitions."""

from itertools import accumulate


class _Cycle:
    """One fixed cut in a directed cycle, shared by every starting phase."""

    __slots__ = ("states", "prefix", "suffix", "built", "join", "unit",
                 "squares", "period", "start", "memo", "digits")

    def __init__(self, states, values, join, unit):
        self.states = states
        self.prefix = [unit, *accumulate(values, join)]
        self.suffix = values
        self.built = len(values) - 1
        self.join, self.unit = join, unit
        self.squares = [self.prefix[-1]]
        self.period = self.start = 0
        self.memo = {}
        self.digits = None

    def binary(self, n):
        powers = self.squares
        k = n.bit_length() - 1
        result = powers[k]
        n ^= 1 << k
        while n:
            k = n.bit_length() - 1
            result = self.join(result, powers[k])
            n ^= 1 << k
        return result

    def power(self, count):
        # Only complete turns beginning at the fixed cut use this table.
        powers = self.squares
        if count == 1 or powers[0] is self.unit:
            return powers[0]
        if count in self.memo:
            return self.memo[count]
        key = count
        join = self.join
        while not self.period and len(powers) < count.bit_length():
            x = powers[-1]
            square = join(x, x)
            if square is x:
                # P^(2m) = P^m, so exponents from m on have period m.
                self.period = self.start = 1 << (len(powers) - 1)
            elif square is self.unit:
                self.period = 1 << len(powers)
            else:
                powers.append(square)
        if self.period and count >= self.start:
            count = self.start + (count - self.start) % self.period

        if not count:
            value = self.unit
        elif count.bit_length() >= 12 and (self.digits is not None or len(self.memo) >= 8):
            # A hot loop can reuse any four adjacent bits at their original
            # place. Materialize only requested digits, at most 16 * 15.
            if self.digits is None:
                self.digits = {}
            digits = self.digits
            value = self.unit
            while count:
                digit = count & (15 << ((count.bit_length() - 1) & ~3))
                if digit not in digits:
                    digits[digit] = self.binary(digit)
                part = digits[digit]
                value = part if value is self.unit else join(value, part)
                count ^= digit
        else:
            value = self.binary(count)
        if len(self.memo) >= 64:
            self.memo.clear()
        self.memo[key] = value
        return value

    def cross(self, phase, count):
        """From phase zero or across the cut. Keep rotations in exact order."""
        turns, end = divmod(phase + count, len(self.states))
        if phase:
            # Materialize only the suffixes that have become necessary.
            i = self.built
            suffix = self.suffix
            while i > phase:
                i -= 1
                suffix[i] = self.join(suffix[i], suffix[i + 1])
            self.built = i
            value = suffix[phase]
            if turns > 1:
                value = self.join(value, self.power(turns - 1))
        elif turns:
            value = self.power(turns)
        else:
            return self.states[end], self.prefix[end]
        if end:
            value = self.join(value, self.prefix[end])
        return self.states[end], value


class _Run:
    """A sparse deterministic graph for one item at one absolute index."""

    __slots__ = ("piece", "index", "scan", "join", "unit", "size",
                 "levels", "routes", "memo")

    def __init__(self, engine, index):
        self.piece = (engine.data[index],)
        self.index = index
        self.scan, self.join = engine.scan, engine.join
        self.unit, self.size = engine.unit, engine.states
        self.levels = [{}]
        self.routes, self.memo = {}, {}

    def block(self, state, depth):
        table = self.levels[depth]
        pair = table.get(state)
        if pair is None:
            if depth:
                mid, a = self.block(state, depth - 1)
                end, b = self.block(mid, depth - 1)
                pair = end, self.join(a, b)
            else:
                pair = self.scan(self.piece, self.index, state)
            table[state] = pair
        return pair

    def short(self, state, count):
        # No guarantee of a repeated state yet. Build only requested jumps.
        level = count.bit_length() - 1
        while len(self.levels) <= level:
            self.levels.append({})
        state, value = self.block(state, level)
        count ^= 1 << level
        while count:
            level = count.bit_length() - 1
            state, part = self.block(state, level)
            value = self.join(value, part)
            count ^= 1 << level
        return state, value

    def explore(self, state, count):
        # Never visit an unrequested step. On an unsuccessful probe the
        # step cache still holds all transitions for binary jumps.
        route = self.routes
        seen, path, terms = {}, [], []
        while state not in route and state not in seen:
            if len(path) == count:
                return
            seen[state] = len(path)
            path.append(state)
            state, value = self.block(state, 0)
            terms.append(value)

        if state in seen:
            end = seen[state]
            ring = _Cycle(path[end:], terms[end:], self.join, self.unit)
            for phase, node in enumerate(ring.states):
                route[node] = ring, phase, 0, self.unit
        else:
            end = len(path)

        ring, phase, distance, tail = route[state]
        for i in range(end - 1, -1, -1):
            tail = self.join(terms[i], tail) if distance else terms[i]
            distance += 1
            route[path[i]] = ring, phase, distance, tail

    def evaluate(self, state, count):
        if count == 1:
            return self.block(state, 0)
        key = state, count
        hit = self.memo.get(key)
        if hit is not None:
            return hit
        route = self.routes.get(state)
        if route is None and (count >= self.size or
                              count >= max(16, 2 * len(self.levels[0]))):
            self.explore(state, count)
            route = self.routes.get(state)
        if route is None:
            pair = self.short(state, count)
        else:
            ring, phase, distance, tail = route
            rest = count - distance
            if rest == 0:
                pair = ring.states[phase], tail
            elif rest < 0 or (phase and phase + rest < len(ring.states)):
                pair = self.short(state, count)
            else:
                pair = ring.cross(phase, rest)
                if distance:
                    pair = pair[0], self.join(tail, pair[1])
        if len(self.memo) >= 128:
            self.memo.clear()
        self.memo[key] = pair
        return pair


class _Span:
    """Hot reply, a witness for its join and optional other incoming states."""

    __slots__ = ("lo", "hi", "left", "right", "state", "pair", "a", "b", "other")

    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi
        self.left = self.right = self.pair = self.other = None
        self.state = -1

    def dirty(self, pos):
        node = self
        while node is not None:
            node.state = -1
            node.other = None
            if node.left is None:
                break
            node = node.left if pos < node.right.lo else node.right


class _Engine:
    __slots__ = ("data", "scan", "join", "unit", "width", "states",
                 "tree", "admit", "recent", "runs", "scale")

    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.scan, self.join = items, scan, join
        self.unit, self.width, self.states = identity, width, states
        blocks = (len(items) + width - 1) // width
        self.scale = len(items) * (1 + max(0, blocks - 1).bit_length())
        self.clear()

    def clear(self):
        self.tree = self.admit = None
        self.recent, self.runs = {}, {}

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        graph = self.runs.get(index)
        if graph is None:
            if len(self.runs) >= 128:
                del self.runs[next(iter(self.runs))]
            self.runs[index] = graph = _Run(self, index)
        return graph.evaluate(state, count)

    def raw(self, lo, hi, state):
        if hi - lo == 1 and lo in self.runs:
            return self.runs[lo].block(state, 0)
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def fold(self, node, lo, hi, state):
        whole = lo == node.lo and hi == node.hi
        if whole:
            if node.state == state:
                return node.pair
            if node.other is not None:
                hit = node.other.get(state)
                if hit is not None:
                    return hit
        length = hi - lo
        if length <= self.width and (whole or length < self.width or lo % self.width):
            pair = self.raw(lo, hi, state)
        else:
            if node.left is None:
                blocks = (node.hi - node.lo + self.width - 1) // self.width
                cut = node.lo + (blocks // 2) * self.width
                node.left = _Span(node.lo, cut)
                node.right = _Span(cut, node.hi)
            cut = node.right.lo
            if hi <= cut:
                return self.fold(node.left, lo, hi, state)
            if lo >= cut:
                return self.fold(node.right, lo, hi, state)
            mid, a = self.fold(node.left, lo, cut, state)
            end, b = self.fold(node.right, cut, hi, mid)
            # Equal outgoing states alone do not certify a contribution.
            # Reuse only when both operands are the very same objects.
            if whole and node.pair is not None and node.a is a and node.b is b:
                value = node.pair[1]
            else:
                value = self.join(a, b)
                if whole:
                    node.a, node.b = a, b
            pair = end, value
        if whole:
            if node.state >= 0:
                # Apportion extra state slots by the length a hit can skip.
                # At any one depth the spans are disjoint.
                if node.other is None:
                    node.other = {}
                elif len(node.other) * self.scale >= 8192 * (node.hi - node.lo):
                    node.other.clear()
                node.other[node.state] = node.pair
            node.state, node.pair = state, pair
        return pair

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.unit
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        length = hi - lo
        if self.tree is None and length > self.width:
            if self.admit is not None and lo < self.admit[1] and self.admit[0] < hi:
                self.tree = _Span(0, len(self.data))
            else:
                self.admit = lo, hi
        if self.tree is None or length < self.width or (length == self.width and lo % self.width):
            pair = self.raw(lo, hi, state)
        else:
            pair = self.fold(self.tree, lo, hi, state)
        if len(self.recent) >= 128:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for i, value in edits:
            if self.data[i] is value:
                continue
            self.data[i] = value
            self.runs.pop(i, None)
            dirty.add(i // self.width)
        if dirty:
            self.recent.clear()
            if 2 * len(dirty) * self.width >= len(self.data):
                self.tree = self.admit = None
            elif self.tree is not None:
                for block in dirty:
                    self.tree.dirty(block * self.width)


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Construct a fresh evaluator for the trusted interval contract."""
    return _Engine(items, scan, join, identity, width, states)
