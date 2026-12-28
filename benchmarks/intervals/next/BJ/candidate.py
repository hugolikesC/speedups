"""Ordered interval products and repeated actions with shared cycle products."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Sparse(dict):
    __slots__ = ()

    def __missing__(self, key):
        return None


def _row(states):
    return [None] * states if states <= 64 else _Sparse()


def _laps(powers, recent, count, join):
    # powers[j] traverses 2**j whole laps from the same anchor.
    if count == 1:
        return powers[0]
    if count in recent:
        return recent[count]
    top = count.bit_length() - 1
    while len(powers) <= top:
        last = powers[-1]
        powers.append(join(last, last))
    value = powers[top]
    rest = count - (1 << top)
    while rest:
        bit = rest.bit_length() - 1
        value = join(value, powers[bit])
        rest -= 1 << bit
    if len(recent) == 16:
        recent.clear()
    recent[count] = value
    return value


class _Action:
    """One item at one fixed offset. States alone label the outgoing edges."""

    __slots__ = ("piece", "index", "scan", "join", "identity", "states",
                 "levels", "routes", "recent", "edges")

    def __init__(self, item, index, scan, join, identity, states):
        self.piece = (item,)
        self.index = index
        self.scan = scan
        self.join = join
        self.identity = identity
        self.states = states
        self.levels = [_row(states)]
        self.routes = _row(states)
        self.recent = {}
        self.edges = 0

    def _jump(self, level, state):
        row = self.levels[level]
        pair = row[state]
        if pair is None:
            if level:
                mid, first = self._jump(level - 1, state)
                end, second = self._jump(level - 1, mid)
                pair = end, self.join(first, second)
            else:
                pair = self.scan(self.piece, self.index, state)
                self.edges += 1
            row[state] = pair
        return pair

    def _route(self, state):
        # Called only when the requested length covers every possible state.
        order = []
        seen = {}
        routes = self.routes
        v = state
        while routes[v] is None and v not in seen:
            seen[v] = len(order)
            order.append(v)
            v = self._jump(0, v)[0]

        steps = self.levels[0]
        record = routes[v]
        if record is None:
            # v is the first repeated vertex. All cycle starts share v as
            # anchor, so no rotation or division of a product is necessary.
            cycle = order[seen[v]:]
            prefix = [self.identity, steps[v][1]]
            for node in cycle[1:]:
                prefix.append(self.join(prefix[-1], steps[node][1]))
            ring = cycle, prefix, [prefix[-1]], {}
            record = routes[v] = (0, ring, self.identity)

        distance, ring = record[:2]
        for node in reversed(order):
            if node == v:
                # The incoming tail ends here, without another lap.
                distance = 0
                continue
            distance += 1
            routes[node] = distance, ring
        return routes[state]

    def _complete(self, state, record):
        # A two-field route has no product to its anchor yet. Materialize
        # only the missing suffixes on the path from this particular start.
        path = []
        steps = self.levels[0]
        while len(record) == 2:
            path.append(state)
            state = steps[state][0]
            record = self.routes[state]
        distance, ring, front = record
        for node in reversed(path):
            value = steps[node][1]
            front = self.join(value, front) if distance else value
            distance += 1
            record = self.routes[node] = (distance, ring, front)
        return record

    def evaluate(self, count, state):
        record = self.routes[state]
        if record is None and count >= self.states:
            record = self._route(state)

        if record is not None and count >= record[0]:
            if len(record) == 2:
                record = self._complete(state, record)
            distance, ring, value = record
            cycle, prefix, powers, recent = ring
            whole, rem = divmod(count - distance, len(cycle))
            if whole:
                body = _laps(powers, recent, whole, self.join)
                value = self.join(value, body) if distance else body
            if rem:
                value = self.join(value, prefix[rem]) if whole or distance else prefix[rem]
            pair = cycle[rem], value
        else:
            # A short walk can stop before the anchor. Only build jumps
            # reached by this request, never the entire transition matrix.
            bit = count.bit_length() - 1
            while len(self.levels) <= bit:
                self.levels.append(_row(self.states))
            end, value = self._jump(bit, state)
            rest = count - (1 << bit)
            while rest:
                bit = rest.bit_length() - 1
                end, part = self._jump(bit, end)
                value = self.join(value, part)
                rest -= 1 << bit
            pair = end, value
        return pair


class _Engine:
    __slots__ = ("data", "copied", "scan", "join", "identity", "width", "states",
                 "blocks", "capacity", "tree", "answers", "actions", "edge_count")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.copied = False
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.states = states
        self.blocks = (len(items) + width - 1) // width
        self.capacity = 1 << (max(1, self.blocks) - 1).bit_length()
        self.clear()

    def clear(self):
        self.tree = None
        self.answers = {}
        self.actions = {}
        self.edge_count = 0

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        action = self.actions.get(index)
        if action is None:
            if len(self.actions) == 128:
                self.actions.clear()
                self.edge_count = 0
            action = self.actions[index] = _Action(
                self.data[index], index, self.scan, self.join, self.identity, self.states)
        if count == 1:
            pair = action.levels[0][state]
            if pair is not None:
                return pair
            pair = action._jump(0, state)
            self.edge_count += 1
        else:
            key = count, state
            recent = action.recent
            pair = recent.get(key)
            if pair is not None:
                return pair
            before = action.edges
            pair = action.evaluate(count, state)
            if len(recent) == 128:
                recent.clear()
            recent[key] = pair
            self.edge_count += action.edges - before
        if self.edge_count > 4096 and self.edge_count > self.states:
            self.actions.clear()
            self.edge_count = 0
        return pair

    def _scan(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _segment(self, pos, start, span, state):
        # Array cells represent aligned groups of blocks. Each resident
        # cell has either one product or a small row of state products.
        tree = self.tree
        row = tree[pos]
        states = self.states
        if row is not None:
            if states == 1:
                return row
            pair = row[state]
            if pair is not None:
                return pair

        if span == 1:
            lo = start * self.width
            pair = self._scan(lo, lo + self.width, state)
        else:
            half = span >> 1
            pair = self._segment(pos * 2, start, half, state)
            if start + half < self.blocks:
                end, part = self._segment(pos * 2 + 1, start + half, half, pair[0])
                pair = end, self.join(pair[1], part)
        if states == 1:
            tree[pos] = pair
        else:
            if row is None:
                row = tree[pos] = _row(states)
            elif states > 64 and len(row) >= 64:
                row.clear()
            row[state] = pair
        return pair

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.identity
        width = self.width
        if hi - lo <= width:
            return self._scan(lo, hi, state)
        key = lo, hi, state
        pair = self.answers.get(key)
        if pair is not None:
            return pair

        if self.tree is None:
            self.tree = [None] * (2 * self.capacity)
        if lo == 0 and hi == len(self.data):
            pair = self._segment(1, 0, self.capacity, state)
        else:
            first = (lo + width - 1) // width
            stop = self.blocks if hi == len(self.data) else hi // width
            pair = None
            if lo < first * width:
                pair = self._scan(lo, first * width, state)
                state = pair[0]
            while first < stop:
                span = 1 << ((stop - first).bit_length() - 1)
                if first:
                    span = min(span, first & -first)
                pos = (self.capacity + first) // span
                state, part = self._segment(pos, first, span, state)
                pair = state, part if pair is None else self.join(pair[1], part)
                first += span
            if stop * width < hi:
                state, part = self._scan(stop * width, hi, state)
                pair = state, part if pair is None else self.join(pair[1], part)

        if len(self.answers) == 64:
            self.answers.clear()
        self.answers[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if not self.copied:
            self.data = list(self.data)
            self.copied = True
        tree = self.tree
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            self.data[pos] = item
            if self.actions:
                action = self.actions.pop(pos, None)
                if action is not None:
                    self.edge_count -= action.edges
            if self.answers:
                self.answers.clear()
            if tree is not None:
                node = self.capacity + pos // self.width
                while node and tree[node] is not None:
                    tree[node] = None
                    node >>= 1
