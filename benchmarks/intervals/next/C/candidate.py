"""Sequence summaries with shared functional cycles for repeated actions."""


class _Cycle:
    """One anchor, its proper prefixes, and powers of one complete turn."""

    __slots__ = ("prefix", "blocks", "high", "previous", "value")

    def __init__(self, prefix, turn):
        self.prefix = prefix
        self.blocks = {1: turn}
        self.high = self.previous = 1
        self.value = turn

    def power(self, count, join):
        if count == self.previous:
            return self.value
        blocks = self.blocks
        if count in blocks:
            return blocks[count]
        delta = count - self.previous
        if delta in blocks:
            self.value = join(self.value, blocks[delta])
            self.previous = count
            return self.value

        # Each cached key is a single nonzero digit at some base-16 place.
        # Powers of two double as the building blocks for missing digits.
        high = self.high
        while 2 * high <= count:
            half = blocks[high]
            high *= 2
            blocks[high] = join(half, half)
        self.high = high

        left = count
        while left:
            shift = (left.bit_length() - 1) & ~3
            key = left & (15 << shift)
            if key in blocks:
                chunk = blocks[key]
            else:
                bit = key & -key
                chunk = blocks[bit]
                rest = key - bit
                while rest:
                    bit = rest & -rest
                    chunk = join(chunk, blocks[bit])
                    rest -= bit
                blocks[key] = chunk
            result = chunk if left == count else join(result, chunk)
            left -= key
        self.previous, self.value = count, result
        return result


class _Action:
    """A position has one outgoing edge per state and at most one open walk."""

    __slots__ = ("index", "piece", "edges", "routes", "walk")

    def __init__(self, index, item):
        self.index, self.piece = index, (item,)
        self.edges = {}
        self.routes = {}
        self.walk = None

    def step(self, state, scan):
        pair = self.edges.get(state)
        if pair is None:
            pair = self.edges[state] = scan(self.piece, self.index, state)
        return pair

    def _resolve(self, seen, tape, join, identity):
        # The walk met an existing route or closed a new cycle at q.
        q, total = tape[-1]
        if q in seen:
            if q == tape[0][0]:
                prefix = tape[:-1]
            else:
                # No inverse is available to remove a nonempty transient.
                prefix = [(q, identity)]
                end, total = self.edges[q]
                while end != q:
                    prefix.append((end, total))
                    end, value = self.edges[end]
                    total = join(total, value)
            self.routes[q] = 0, identity, _Cycle(prefix, total)

        # Record the ordered product from each new state to the same anchor.
        distance, product, cycle = self.routes[q]
        for s in reversed(seen):
            if s == q:
                distance = 0
                continue
            edge = self.edges[s][1]
            product = join(edge, product) if distance else edge
            distance += 1
            self.routes[s] = distance, product, cycle

    def run(self, start, count, scan, join, identity):
        route = self.routes.get(start)
        if route is None or count < route[0]:
            # Retain one partial trajectory for growing or shrinking prefixes.
            if self.walk is None or self.walk[0] != start:
                self.walk = start, {}, [(start, identity)]
            _, seen, tape = self.walk
            while len(tape) <= count:
                q, total = tape[-1]
                if route is None:
                    if q in seen or q in self.routes:
                        self._resolve(seen, tape, join, identity)
                        route = self.routes[start]
                        if count >= route[0]:
                            self.walk = None
                            break
                    else:
                        seen[q] = None
                end, value = self.step(q, scan)
                tape.append((end, value if len(tape) == 1 else join(total, value)))
            else:
                return tape[count]

        distance, before, cycle = route
        turns, tail = divmod(count - distance, len(cycle.prefix))
        end, after = cycle.prefix[tail]
        if turns:
            body = cycle.power(turns, join)
            total = join(before, body) if distance else body
        elif distance:
            total = before
        else:
            return cycle.prefix[tail]
        return end, join(total, after) if tail else total


class _Engine:
    __slots__ = ("items", "scan", "join", "identity", "width", "leaves",
                 "limit", "used", "actions", "recent", "tree", "warm")

    def __init__(self, items, scan, join, identity, width, states):
        self.items, self.scan, self.join, self.identity = items, scan, join, identity
        self.width = width
        blocks = (len(items) + width - 1) // width
        self.leaves = 1 << max(0, blocks - 1).bit_length()
        self.limit = max(4096, 2 * states)
        self.clear()

    def clear(self):
        self.actions, self.tree, self.recent = {}, {}, {}
        self.used = 0
        self.warm = False

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        key = index, count, state, 1
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        action = self.actions.get(index)
        if self.used > self.limit:
            self.actions.clear()
            self.used = 0
            if action is not None:
                self.actions[index] = action
                self.used = len(action.edges)
        if action is None:
            action = self.actions[index] = _Action(index, self.items[index])
        old = len(action.edges)
        if count == 1:
            pair = action.step(state, self.scan)
        elif count <= 3:
            end, total = action.step(state, self.scan)
            for _ in range(count - 1):
                end, value = action.step(end, self.scan)
                total = self.join(total, value)
            pair = end, total
        else:
            pair = action.run(state, count, self.scan, self.join, self.identity)
        self.used += len(action.edges) - old
        if len(self.recent) >= 512:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.items[lo:hi]), lo, state)

    def _node(self, number, start, size, state):
        # One most recent incoming state per reached segment.
        saved = self.tree.get(number)
        if saved is not None and saved[0] == state:
            return saved[1]
        if size == self.width:
            pair = self._raw(start, start + size, state)
        else:
            half = size // 2
            pair = self._node(number * 2, start, half, state)
            if start + half < len(self.items):
                end, b = self._node(number * 2 + 1, start + half, half, pair[0])
                pair = end, self.join(pair[1], b)
        self.tree[number] = state, pair
        return pair

    def _range(self, lo, hi, state):
        width = self.width
        first, stop = (lo + width - 1) // width, hi // width
        pair = None
        if first * width > lo:
            pair = self._raw(lo, first * width, state)
            state = pair[0]
        while first < stop:
            size = first & -first
            if not size or size > stop - first:
                size = 1 << ((stop - first).bit_length() - 1)
            number = (self.leaves + first) // size
            part = self._node(number, first * width, size * width, state)
            state = part[0]
            pair = part if pair is None else (state, self.join(pair[1], part[1]))
            first += size
        if stop * width < hi:
            state, value = self._raw(stop * width, hi, state)
            pair = state, self.join(pair[1], value)
        return pair

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        if hi - lo < 2 * self.width:
            result = self._raw(lo, hi, state)
        elif lo == 0 and hi == len(self.items):
            result = self._node(1, 0, self.leaves * self.width, state)
            self.warm = True
        elif not self.warm:
            result = self._raw(lo, hi, state)
            self.warm = True
        else:
            result = self._range(lo, hi, state)
        if len(self.recent) >= 512:
            self.recent.clear()
        self.recent[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.items) is tuple:
            self.items = list(self.items)
        for pos, item in edits:
            if item is self.items[pos]:
                continue
            self.items[pos] = item
            self.recent.clear()
            old = self.actions.pop(pos, None)
            if old is not None:
                self.used -= len(old.edges)
            if self.tree:
                node = self.leaves + pos // self.width
                while self.tree.pop(node, None) is not None:
                    node //= 2


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
