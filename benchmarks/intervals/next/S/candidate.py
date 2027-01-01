"""Editable ordered reductions over trusted immutable inputs."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


def _cat(join, zero, a, b):
    if a is zero:
        return b
    if b is zero:
        return a
    return join(a, b)


def _merge(join, zero, a, b):
    """Preserve an existing exact pair if the callback supplies a witness."""
    x, y = a[1], b[1]
    z = _cat(join, zero, x, y)
    if z is y:
        return b
    if z is x and a[0] == b[0]:
        return a
    return b[0], z


class _Index:
    __slots__ = ("data", "n", "scan", "join", "zero", "w", "states", "blocks",
                 "power", "credit", "recent", "runs", "tree", "marks", "cuts",
                 "deep", "front", "shift")

    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.shift = self.n.bit_length()
        self.scan, self.join, self.zero = scan, join, identity
        self.w, self.states = width, states
        self.blocks = (self.n + width - 1) // width
        self.power = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.credit = 0
        self.recent, self.runs = {}, {}
        self.tree = self.marks = None
        self.cuts = {} if self.states == 1 else None
        self.deep, self.front = [], []

    def replace(self, edits):
        changed = False
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            if not changed:
                if type(self.data) is tuple:
                    self.data = list(self.data)
                self.recent.clear()
                self.cuts = None
                changed = True
            self.data[pos] = value
            self.runs.pop(pos, None)
            marks = self.marks
            if marks is not None:
                i = self._leaf(pos // self.w)
                if self.states == 1 and marks[1] == 0:
                    # A complete root allows repair from the leaves up.
                    if marks[i] == 0:
                        marks[i] = -1
                        (self.deep if i >= self.power else self.front).append(i)
                else:
                    self._retire(i)

    def _retire(self, i):
        dirty = -2 if self.states == 1 else -1
        marks = self.marks
        while i and marks[i] >= 0:
            marks[i] = dirty
            i >>= 1

    def _leaf(self, block):
        # In order, deep leaves occupy [P, 2B), shallow ones [B, P).
        i = self.power + block
        return i if i < 2 * self.blocks else i - self.blocks

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _read(self, i, state):
        block = i - self.power
        if block < 0:
            block += self.blocks
        lo = block * self.w
        return self._raw(lo, lo + self.w, state)

    def _repair(self):
        # Process deep leaves first. Their parents and the shallow leaves
        # form a single level, then append each affected parent at most once.
        tree, marks = self.tree, self.marks
        try:
            for queue in (self.deep, self.front):
                cursor = 0
                while cursor < len(queue):
                    i = queue[cursor]
                    cursor += 1
                    if i >= self.blocks:
                        pair = self._read(i, 0)
                    else:
                        pair = _merge(self.join, self.zero, tree[2 * i], tree[2 * i + 1])
                    marks[i] = 0
                    if pair[1] is tree[i][1]:
                        continue
                    tree[i] = pair
                    parent = i >> 1
                    if parent and marks[parent] == 0:
                        marks[parent] = -1
                        self.front.append(parent)
                queue.clear()
        except BaseException:
            self.clear()
            raise
        return tree[1]

    def _node(self, i, state):
        marks, tree = self.marks, self.tree
        old = tree[i]
        if marks[i] == state:
            return old
        if i >= self.blocks:
            pair = self._read(i, state)
        else:
            a = self._node(i * 2, state)
            b = self._node(i * 2 + 1, a[0])
            # A suspect (-2) becomes forced (-1) if either child changed,
            # even when a smaller query repaired that child earlier.
            if marks[i] == -2:
                marks[i] = state
                return old
            pair = _merge(self.join, self.zero, a, b)
        if old is not None and pair[0] == old[0] and pair[1] is old[1]:
            pair = old
        elif self.states == 1 and i > 1:
            marks[i >> 1] = -1
        tree[i], marks[i] = pair, state
        return pair

    def _cross(self, first, stop):
        """Learn disjoint suffixes and prefixes at busy static cuts."""
        half = 1 << ((first ^ (stop - 1)).bit_length() - 1)
        if 8 * half < self.power:
            return None
        mid = first // half * half + half
        record = self.cuts.get(mid)
        if record is None:
            self.cuts[mid] = [max(8, 2 * half // half.bit_length()), [], []]
            return None
        if record[0]:
            record[0] -= 1
            return None
        left, right = record[1], record[2]
        while len(left) < mid - first:
            p = self._node(self._leaf(mid - len(left) - 1), 0)
            left.append(_merge(self.join, self.zero, p, left[-1]) if left else p)
        while len(right) < stop - mid:
            p = self._node(self._leaf(mid + len(right)), 0)
            right.append(_merge(self.join, self.zero, right[-1], p) if right else p)
        return _merge(self.join, self.zero, left[mid - first - 1], right[stop - mid - 1])

    def _cover(self, first, stop, state):
        if self.cuts is not None and stop - first >= 8:
            pair = self._cross(first, stop)
            if pair is not None:
                return pair
        # Project shallow leaves onto two virtual deep slots apiece.
        p, b = self.power, self.blocks
        left, right = p + first, p + stop
        if left >= 2 * b:
            left = (left - b) * 2
        if right >= 2 * b:
            right = (right - b) * 2
        pair = None
        while left < right:
            size = left & -left
            if size > right - left:
                size = 1 << ((right - left).bit_length() - 1)
            next_pair = self._node(left >> (size.bit_length() - 1), state)
            pair = next_pair if pair is None else _merge(self.join, self.zero, pair, next_pair)
            state = next_pair[0]
            left += size
        return pair

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.zero
        if length == self.n and self.states == 1 and self.tree is not None:
            if self.deep or self.front:
                return self._repair()
            return self._node(1, state)
        key = (lo << self.shift) | hi
        if self.states != 1:
            key = key * self.states + state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        w = self.w
        if length >= 2 * w and self.tree is None:
            self.credit += length
            if self.credit >= self.n:
                self.tree = [None] * (2 * self.blocks)
                self.marks = [-1] * (2 * self.blocks)
        if self.tree is None or length < 2 * w:
            pair = self._raw(lo, hi, state)
        elif length == self.n:
            pair = self._node(1, state)
            if self.states == 1:
                return pair
        else:
            # A partial query should repair only the branches it needs.
            if self.deep or self.front:
                for queue in (self.deep, self.front):
                    for i in queue:
                        self._retire(i >> 1)
                    queue.clear()
            first = (lo + w - 1) // w
            stop = self.blocks if hi == self.n else hi // w
            if first * w > lo:
                a = self._raw(lo, first * w, state)
                b = self._cover(first, stop, a[0])
                pair = _merge(self.join, self.zero, a, b)
            else:
                pair = self._cover(first, stop, state)
            if stop * w < hi:
                b = self._raw(stop * w, hi, pair[0])
                pair = _merge(self.join, self.zero, pair, b)
        if len(self.recent) >= 128:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        run = self.runs.get(index)
        if run is None:
            if len(self.runs) == 128:
                del self.runs[next(iter(self.runs))]
            run = self.runs[index] = _Orbit(self.data[index], index)
        if count == 1:
            return run.step(state, self.scan)
        key = count * self.states + state
        pair = run.answers.get(key)
        if pair is None:
            pair = run.solve(self, state, count)
            if len(run.answers) >= 128:
                run.answers.clear()
            run.answers[key] = pair
        return pair


class _Orbit:
    """Share one-step callbacks and routes to a fixed phase of each cycle."""

    __slots__ = ("piece", "index", "steps", "routes", "answers")

    def __init__(self, item, index):
        self.piece, self.index = (item,), index
        self.steps, self.routes, self.answers = {}, {}, {}

    def step(self, state, scan):
        pair = self.steps.get(state)
        if pair is None:
            pair = self.steps[state] = scan(self.piece, self.index, state)
        return pair

    def learn(self, engine, state, count):
        seen, path = {}, []
        q = state
        while q not in self.routes and q not in seen:
            if len(path) == count:
                return None
            seen[q] = len(path)
            path.append(q)
            q = self.step(q, engine.scan)[0]

        join, zero = engine.join, engine.zero
        if q in self.routes:
            distance, tail, cycle = self.routes[q]
        else:
            phases = path[seen[q]:]
            prefix = [zero]
            for s in phases:
                prefix.append(_cat(join, zero, prefix[-1], self.steps[s][1]))
            turn = prefix.pop()
            cycle = _Cycle(phases, prefix, turn)
            distance, tail = 0, zero

        for s in reversed(path):
            if s == q:
                distance, tail = 0, zero
            else:
                distance += 1
                tail = _cat(join, zero, self.steps[s][1], tail)
            self.routes[s] = distance, tail, cycle
        return self.routes[state]

    def solve(self, engine, state, count):
        join, zero = engine.join, engine.zero
        route = self.routes.get(state)
        if route is None and count >= 8:
            route = self.learn(engine, state, count)
        if route is not None and count >= route[0]:
            distance, tail, cycle = route
            turns, end = divmod(count - distance, len(cycle.phases))
            if turns:
                tail = _cat(join, zero, tail, cycle.power(turns, join, zero))
            return cycle.phases[end], _cat(join, zero, tail, cycle.prefix[end])
        total = zero
        for _ in range(count):
            state, value = self.step(state, engine.scan)
            total = _cat(join, zero, total, value)
        return state, total


class _Cycle:
    __slots__ = ("phases", "prefix", "powers", "fixed", "recent")

    def __init__(self, phases, prefix, turn):
        self.phases, self.prefix = phases, prefix
        self.powers, self.fixed, self.recent = [turn], False, {}

    def power(self, count, join, zero):
        if self.fixed and len(self.powers) == 1:
            return self.powers[0]
        if count in self.recent:
            return self.recent[count]
        left, total, powers = count, zero, self.powers
        while left:
            bit = left & -left
            level = bit.bit_length() - 1
            while level >= len(powers) and not self.fixed:
                p = powers[-1]
                square = _cat(join, zero, p, p)
                if square is p:
                    self.fixed = True
                else:
                    powers.append(square)
            if level >= len(powers):
                if total is not powers[-1]:
                    total = _cat(join, zero, total, powers[-1])
                break
            value = _cat(join, zero, total, powers[level])
            if value is total:
                # All remaining factors are multiples of the absorbed power.
                break
            total = value
            left -= bit
        if len(self.recent) == 8:
            self.recent.clear()
        self.recent[count] = total
        return total
