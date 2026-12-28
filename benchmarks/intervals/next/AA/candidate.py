"""Demand-driven interval summaries and finite-state repetition."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.root = 1 << max(0, self.blocks - 1).bit_length()
        self.single = states == 1
        self.variants = min(states, 4)
        self.clear()

    def clear(self):
        self.recent = {}
        self.runs = {}
        self.previous = None
        self.tree = {}
        self.cover = (0, 0)
        self.built = 0
        self.cold = 0
        self.wait = 0
        self.penalty = 2
        self.page = self.patch = None
        self.local = False

    def _raw(self, lo, hi, state):
        data = self.data
        if type(data) is tuple:
            piece = data[lo:hi]
        elif lo == 0 and hi >= self.n:
            piece = tuple(data)
        else:
            piece = tuple(data[lo:hi])
        return self.scan(piece, lo, state)

    def _node(self, node, start, size, state):
        # Bound state fanout independently of the size of the state space.
        slot = self.tree.get(node)
        if slot is not None:
            if self.single:
                return slot
            hit = slot.get(state)
            if hit is not None:
                return hit
        if size == self.width:
            self.built += min(size, self.n - start)
            pair = self._raw(start, start + size, state)
        else:
            half = size >> 1
            pair = self._node(2 * node, start, half, state)
            if start + half < self.n:
                end, tail = self._node(2 * node + 1, start + half, half, pair[0])
                pair = end, self.join(pair[1], tail)
        if self.single:
            self.tree[node] = pair
        elif slot is None or len(slot) == self.variants:
            self.tree[node] = {state: pair}
        else:
            slot[state] = pair
        return pair

    def _indexed(self, lo, hi, state):
        w = self.width
        if lo == 0 and hi == self.n:
            return self._node(1, 0, self.root * w, state)
        left = (lo + w - 1) // w
        stop = self.blocks if hi == self.n else hi // w
        result = None
        if lo < left * w:
            self.built += left * w - lo
            result = self._raw(lo, left * w, state)
            state = result[0]
        while left < stop:
            count = 1 << ((stop - left).bit_length() - 1)
            if left:
                count = min(count, left & -left)
            node = (self.root + left) // count
            part = self._node(node, left * w, count * w, state)
            state = part[0]
            result = part if result is None else (state, self.join(result[1], part[1]))
            left += count
        if stop * w < hi:
            self.built += hi - stop * w
            state, tail = self._raw(stop * w, hi, state)
            result = state, self.join(result[1], tail)
        return result

    def _retire(self):
        self.tree.clear()
        self.cover = (0, 0)
        self.cold = 0
        self.wait = self.penalty
        self.penalty = min(64, 2 * self.penalty)

    def _patched(self):
        # Two successive edit batches confined to one block. Retain only
        # the two flanks if there is no full index to draw them from.
        lo = self.page * self.width
        hi = min(lo + self.width, self.n)
        if self.patch is None:
            fetch = self._indexed if self.cover == (0, self.n) else self._raw
            left = fetch(0, lo, 0) if lo else None
            right = fetch(hi, self.n, 0) if hi < self.n else None
            self.patch = left, right
        left, right = self.patch
        value = self._raw(lo, hi, 0)[1]
        if left is not None:
            value = self.join(left[1], value)
        if right is not None:
            value = self.join(value, right[1])
        return 0, value

    def _range(self, lo, hi, state):
        length = hi - lo
        overlap = 0
        if self.previous is not None:
            a, b, incoming, saved = self.previous
            overlap = min(b, hi) - max(a, lo)
            # An intact contained answer can be extended without any index.
            if (saved is not None and lo <= a and b <= hi and
                    (self.single or (lo == a and incoming == state))):
                end, total = saved
                if lo < a:
                    total = self.join(self._raw(lo, a, state)[1], total)
                if b < hi:
                    end, tail = self._raw(b, hi, end)
                    total = self.join(total, tail)
                return end, total
        if self.local and lo == 0 and hi == self.n:
            return self._patched()
        if self.wait:
            self.wait -= 1
            return self._raw(lo, hi, state)
        left, right = self.cover
        covered = min(hi, right) - max(lo, left)
        if 2 * max(covered, overlap) < length:
            return self._raw(lo, hi, state)

        self.built = 0
        pair = self._indexed(lo, hi, state)
        if covered > 0:
            self.cover = min(left, lo), max(right, hi)
        else:
            self.cover = lo, hi
        # Count scanned positions including partial edges and state misses.
        if 4 * self.built >= 3 * length:
            self.cold += 1
            if self.cold > self.variants:
                self._retire()
        else:
            self.cold = 0
            self.penalty = 2
        return pair

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if 1 < hi - lo < self.width:
            return self._raw(lo, hi, state)
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        if hi - lo < 2 * self.width:
            pair = self._raw(lo, hi, state)
        else:
            pair = self._range(lo, hi, state)
            self.previous = lo, hi, state, pair
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, runs = self.data, self.runs
        dirty = set()
        for i, value in edits:
            if data[i] is not value:
                data[i] = value
                dirty.add(i // self.width)
                if runs:
                    runs.pop(i, None)
        if not dirty:
            return
        self.recent.clear()
        page = next(iter(dirty)) if self.single and len(dirty) == 1 else None
        self.local = page is not None and page == self.page
        if not self.local:
            self.patch = None
        self.page = page
        if 3 * len(dirty) >= self.blocks:
            self.previous = None
            if self.tree:
                self._retire()
            return
        if self.previous is not None:
            a, b, state, saved = self.previous
            if saved is not None and (page is None or
                                      a // self.width <= page <= (b - 1) // self.width):
                self.previous = a, b, state, None
        if self.tree:
            for block in dirty:
                node = self.root + block
                while node and self.tree.pop(node, None) is not None:
                    node >>= 1

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        run = self.runs.get(index)
        if run is None:
            if count == 1:
                return self.query(index, index + 1, state)
            if len(self.runs) == 128:
                self.runs.clear()
            run = self.runs[index] = _Run((self.data[index],), index,
                                          self.scan, self.join, self.identity)
        return run.answer(state, count)


class _Run:
    """Share one cycle and its powers among every path that reaches it."""

    def __init__(self, piece, index, scan, join, identity):
        self.piece, self.index = piece, index
        self.scan, self.join, self.identity = scan, join, identity
        self.steps = {}
        self.paths = {}
        self.recent = {}

    def _step(self, state):
        pair = self.steps.get(state)
        if pair is None:
            pair = self.steps[state] = self.scan(self.piece, self.index, state)
        return pair

    def _discover(self, state, count):
        seen = {}
        trail = []
        while state not in self.paths and state not in seen:
            if len(trail) == count:
                return
            seen[state] = len(trail)
            trail.append(state)
            state = self._step(state)[0]
        if state in seen:
            # Use the first repeated state as the cycle's common origin.
            cut = seen[state]
            prefix = [(state, self.identity)]
            for s in trail[cut:]:
                end, part = self.steps[s]
                prefix.append((end, self.join(prefix[-1][1], part)))
            powers = [prefix.pop()[1]]
            self.paths[state] = (0, self.identity, prefix, powers)
        distance, value, prefix, powers = self.paths[state]
        for s in reversed(trail):
            if s == state:
                distance, value = 0, self.identity
            else:
                distance += 1
                value = self.join(self.steps[s][1], value)
                self.paths[s] = distance, value, prefix, powers

    def answer(self, state, count):
        if count == 1:
            return self._step(state)
        key = state, count
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        if count > 8 and state not in self.paths:
            self._discover(state, count)
        path = self.paths.get(state)
        if path is None or count < path[0]:
            end, total = self._step(state)
            for _ in range(count - 1):
                end, value = self._step(end)
                total = self.join(total, value)
        else:
            distance, total, prefix, powers = path
            turns, tail = divmod(count - distance, len(prefix))
            while len(powers) < turns.bit_length():
                powers.append(self.join(powers[-1], powers[-1]))
            while turns:
                level = turns.bit_length() - 1
                total = self.join(total, powers[level])
                turns -= 1 << level
            end, value = prefix[tail]
            if tail:
                total = self.join(total, value)
        pair = end, total
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = pair
        return pair
