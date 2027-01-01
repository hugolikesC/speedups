"""Online ordered range reductions, sparse edits and repeated transitions."""


class _Spans:
    """Lazy disjoint sparse table on blocks. Only the requested arms grow."""

    __slots__ = ("size", "leaves", "arms")

    def __init__(self, n, size):
        self.size = size
        blocks = (n + size - 1) // size
        self.leaves = [None] * blocks
        self.arms = [None] * blocks

    def leaf(self, i, data, scan):
        pair = self.leaves[i]
        if pair is None:
            start = i * self.size
            pair = self.leaves[i] = scan(tuple(data[start:start + self.size]), start, 0)
        return pair[1]

    def read(self, lo, hi, data, scan, join):
        size = self.size
        i = (lo + size - 1) // size
        j = (len(self.leaves) if hi == len(data) else hi // size) - 1
        if i == j:
            total = self.leaf(i, data, scan)
        else:
            # Highest differing bit locates the unique separating midpoint.
            shift = (i ^ j).bit_length() - 1
            mid = (j >> shift) << shift
            arms = self.arms[mid]
            if arms is None:
                arms = self.arms[mid] = ([self.leaf(mid - 1, data, scan)],
                                         [self.leaf(mid, data, scan)])
            left, right = arms
            while len(left) < mid - i:
                x = self.leaf(mid - 1 - len(left), data, scan)
                left.append(join(x, left[-1]))
            while len(right) <= j - mid:
                x = self.leaf(mid + len(right), data, scan)
                right.append(join(right[-1], x))
            total = join(left[mid - i - 1], right[j - mid])

        if lo < i * size:
            total = join(scan(tuple(data[lo:i * size]), lo, 0)[1], total)
        end = (j + 1) * size
        if end < hi:
            total = join(total, scan(tuple(data[end:hi]), end, 0)[1])
        return 0, total


class _Whole:
    """A clipped tournament over blocks, repaired only for an observed root."""

    __slots__ = ("layers", "dirty")

    def __init__(self, data, width, scan, join):
        row = [scan(tuple(data[i:i + width]), i, 0)[1]
               for i in range(0, len(data), width)]
        self.layers = [row]
        self.dirty = set()
        while len(row) > 1:
            parents = [join(row[i], row[i + 1]) for i in range(0, len(row) - 1, 2)]
            if len(row) & 1:
                parents.append(row[-1])
            self.layers.append(parents)
            row = parents

    def root(self, data, width, scan, join):
        if self.dirty:
            row = self.layers[0]
            pending = set()
            for i in self.dirty:
                start = i * width
                value = scan(tuple(data[start:start + width]), start, 0)[1]
                if row[i] is not value:
                    row[i] = value
                    pending.add(i >> 1)
            for parent in self.layers[1:]:
                if not pending:
                    break
                following = set()
                for i in pending:
                    j = i * 2
                    value = join(row[j], row[j + 1]) if j + 1 < len(row) else row[j]
                    if parent[i] is not value:
                        parent[i] = value
                        following.add(i >> 1)
                row, pending = parent, following
            self.dirty.clear()
        return 0, self.layers[-1][0]


def _laps(powers, recent, count, join):
    """Whole laps start and end at the same state. The contributions are opaque."""
    if count in recent:
        return recent[count]
    top = count.bit_length() - 1
    while len(powers) <= top:
        powers.append(join(powers[-1], powers[-1]))
    answer = powers[top]
    rest = count ^ (1 << top)
    while rest:
        bit = rest.bit_length() - 1
        answer = join(answer, powers[bit])
        rest ^= 1 << bit
    if len(recent) == 32:
        recent.clear()
    recent[count] = answer
    return answer


class _Step:
    """One transition graph per repeated position, explored from visited states."""

    __slots__ = ("index", "piece", "edges", "routes", "memo")

    def __init__(self, index, item):
        self.index = index
        self.piece = (item,)
        self.edges = {}
        self.routes = {}
        self.memo = {}

    def edge(self, state, scan):
        pair = self.edges.get(state)
        if pair is None:
            pair = self.edges[state] = scan(self.piece, self.index, state)
        return pair

    def discover(self, state, count, scan, join, identity):
        path = []
        seen = {}
        while state not in self.routes and state not in seen:
            if len(path) == count:
                # The request ended before we saw a cycle. Fold just this path.
                total = path[0][1]
                for i in range(1, count):
                    total = join(total, path[i][1])
                return state, total
            seen[state] = len(path)
            end, value = self.edge(state, scan)
            path.append((state, value))
            state = end

        if state in seen:
            # Choose this first repeated state as a common lap boundary.
            prefix = []
            total = identity
            for node, value in path[seen[state]:]:
                prefix.append((node, total))
                total = value if node == state else join(total, value)
            self.routes[state] = 0, identity, (prefix, [total], {})

        distance, tail, cycle = self.routes[state]
        for node, value in reversed(path):
            if node == state:
                distance, tail = 0, identity
            else:
                tail = join(value, tail) if distance else value
                distance += 1
                self.routes[node] = distance, tail, cycle

    def run(self, state, count, scan, join, identity):
        if count == 1:
            return self.edge(state, scan)
        key = state, count
        pair = self.memo.get(key)
        if pair is not None:
            return pair
        if len(self.memo) == 128:
            self.memo.clear()
        if count > 4 and state not in self.routes:
            pair = self.discover(state, count, scan, join, identity)
            if pair is not None:
                self.memo[key] = pair
                return pair
        route = self.routes.get(state)
        if route is None or count < route[0]:
            end, total = self.edge(state, scan)
            for _ in range(count - 1):
                end, value = self.edge(end, scan)
                total = join(total, value)
        else:
            distance, total, (prefix, powers, recent) = route
            laps, rem = divmod(count - distance, len(prefix))
            if laps:
                value = _laps(powers, recent, laps, join)
                total = join(total, value) if distance else value
            end, rest = prefix[rem]
            if rem:
                total = join(total, rest) if distance or laps else rest
        pair = self.memo[key] = end, total
        return pair


class _View:
    __slots__ = ("data", "scan", "join", "identity", "width", "direct_below",
                 "memo", "local", "steps", "spans", "whole", "edited", "credit")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.direct_below = max(2, width) if states == 1 else len(items) + 1
        self.clear()

    def clear(self):
        self.memo = {}
        self.local = {}
        self.steps = {}
        self.spans = self.whole = None
        self.edited = False
        self.credit = len(self.data)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        length = hi - lo
        width = self.width
        key = lo, hi, state
        if self.edited and length <= width:
            # Any such request touches its starting block and at most one more.
            block = lo // width
            memo = self.local.get(block)
            if memo is None:
                if len(self.local) == 16:
                    self.local.clear()
                memo = self.local[block] = {}
            limit = 32
        else:
            memo = self.memo
            limit = 512
        pair = memo.get(key)
        if pair is not None:
            return pair
        data = self.data
        if length < self.direct_below:
            pair = self.scan(tuple(data[lo:hi]), lo, state)
        elif self.edited and length == len(data) and length >= 2 * width:
            if self.whole is None:
                self.whole = _Whole(data, width, self.scan, self.join)
            try:
                pair = self.whole.root(data, width, self.scan, self.join)
            except BaseException:
                # A partial bottom-up repair cannot be used again.
                self.whole = None
                raise
        elif self.credit >= length:
            self.credit -= length
            pair = self.scan(tuple(data[lo:hi]), lo, state)
        else:
            if self.spans is None:
                self.spans = _Spans(len(data), max(1, width // 4))
                self.credit = 0
            pair = self.spans.read(lo, hi, data, self.scan, self.join)
        if len(memo) == limit:
            memo.clear()
        memo[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        changed = False
        for pos, item in edits:
            if data[pos] is item:
                continue
            data[pos] = item
            changed = True
            if self.local or self.whole is not None:
                block = pos // self.width
                if self.local:
                    self.local.pop(block, None)
                    self.local.pop(block - 1, None)
                if self.whole is not None:
                    self.whole.dirty.add(block)
            if self.steps:
                self.steps.pop(pos, None)
        if changed:
            self.edited = True
            self.spans = None
            self.credit = len(data)
            self.memo.clear()

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        step = self.steps.get(index)
        if step is None:
            if len(self.steps) == 64:
                self.steps.clear()
            step = self.steps[index] = _Step(index, self.data[index])
        return step.run(state, count, self.scan, self.join, self.identity)


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Create a fresh evaluator for valid inputs under the interval contract."""
    return _View(items, scan, join, identity, width, states)
