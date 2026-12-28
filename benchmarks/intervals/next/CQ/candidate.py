"""Ordered reductions using one anchor per orbit and disjoint range summaries."""


class _Lap:
    """One canonical rotation of a directed cycle, shared by all entry phases."""

    __slots__ = ("prefix", "powers", "recent")

    def __init__(self, cycle, edges, join, zero):
        prefix = [(cycle[0], zero)]
        for s in cycle:
            dest, value = edges[s]
            if len(prefix) > 1:
                value = join(prefix[-1][1], value)
            prefix.append((dest, value))
        self.powers = [prefix.pop()[1]]
        self.prefix = prefix
        self.recent = {}

    def whole(self, n, join):
        memo = self.recent
        if n in memo:
            return memo[n]
        powers = self.powers
        high = n.bit_length() - 1
        while len(powers) <= high:
            part = powers[-1]
            powers.append(join(part, part))
        result = powers[high]
        rest = n ^ (1 << high)
        while rest:
            bit = rest.bit_length() - 1
            result = join(result, powers[bit])
            rest ^= 1 << bit
        if len(memo) >= 16:
            memo.clear()
        memo[n] = result
        return result


def _link(path, known, edges, routes, join):
    """Prepend a simple path to an existing route to the anchor."""
    distance, after, lap = routes[known]
    for src in reversed(path):
        value = edges[src][1]
        after = join(value, after) if distance else value
        distance += 1
        routes[src] = distance, after, lap


def _discover(index, item, start, count, graph, scan, join, zero):
    edges, routes, frontier = graph
    # Retain only the latest unfinished path per position. Its prefixes can
    # answer shorter requests or grow without rescanning the visited states.
    if frontier and frontier[0][0] == start:
        path, seen, prefix, s = frontier
        if count <= len(path):
            return prefix[count - 1]
    else:
        path, seen, prefix, s = [], {}, [], start
    frontier.clear()
    while s not in routes and s not in seen and len(path) < count:
        seen[s] = len(path)
        path.append(s)
        edge = edges.get(s)
        if edge is None:
            edge = edges[s] = scan((item,), index, s)
        s = edge[0]
    if len(path) == count:
        for i in range(len(prefix), count):
            dest, value = edges[path[i]]
            if i:
                value = join(prefix[-1][1], value)
            prefix.append((dest, value))
        frontier.extend((path, seen, prefix, s))
        return prefix[-1]
    if s in seen:
        split = seen[s]
        cycle = path[split:]
        routes[s] = 0, zero, _Lap(cycle, edges, join, zero)
        # Other cycle phases link back here only if later used as entries.
        del path[split:]
    elif len(path) + routes[s][0] > count:
        return
    _link(path, s, edges, routes, join)


def _walk(index, item, start, count, edges, scan, join):
    """A short path or a request ending before the canonical anchor."""
    edge = edges.get(start)
    if edge is None:
        edge = edges[start] = scan((item,), index, start)
    state, total = edge
    for _ in range(count - 1):
        edge = edges.get(state)
        if edge is None:
            edge = edges[state] = scan((item,), index, state)
        state, part = edge
        total = join(total, part)
    return state, total


def _repeat(index, item, start, count, graph, scan, join, zero):
    edges, routes, _ = graph
    if count > 8 and start not in routes:
        prefix = _discover(index, item, start, count, graph, scan, join, zero)
        if prefix is not None:
            return prefix
    route = routes.get(start)
    if route is None or count < route[0]:
        return _walk(index, item, start, count, edges, scan, join)
    distance, lead, lap = route
    if count == distance:
        return lap.prefix[0][0], lead
    rounds, tail = divmod(count - distance, len(lap.prefix))
    state, value = lap.prefix[tail]
    if rounds:
        full = lap.whole(rounds, join)
        value = join(full, value) if tail else full
    if distance:
        value = join(lead, value)
    return state, value


def _cuts(data, width, scan, join):
    """Two disjoint summaries cover any run of at least two complete tiles."""
    size = len(data) // width
    leaves = [scan(tuple(data[i:i + width]), i, 0)[1]
              for i in range(0, size * width, width)]
    levels = [leaves]
    half = 2
    while half < size:
        layer = leaves.copy()
        for mid in range(half, size, 2 * half):
            for i in range(mid - 2, mid - half - 1, -1):
                layer[i] = join(leaves[i], layer[i + 1])
            for i in range(mid + 1, min(size, mid + half)):
                layer[i] = join(layer[i - 1], leaves[i])
        levels.append(layer)
        half *= 2
    return levels


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.zero = scan, join, identity
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.tile = max(16, width // 4)
        self.stateless = states == 1
        self.limit = max(4096, states)
        self.clear()

    def clear(self):
        self.graphs, self.runs = {}, {}
        self.edge_count = 0
        self.tree, self.answers = {}, {}
        self.work = 0
        self.cuts = None

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        key = index, count, state
        found = self.runs.get(key)
        if found is not None:
            return found
        graph = self.graphs.get(index)
        if graph is None:
            graph = self.graphs[index] = ({}, {}, [])
        edges = graph[0]
        before = len(edges)
        result = _repeat(index, self.data[index], state, count, graph,
                         self.scan, self.join, self.zero)
        self.edge_count += len(edges) - before
        if self.edge_count > self.limit:
            self.graphs = {index: graph}
            self.edge_count = len(edges)
        if len(self.runs) >= 2048:
            self.runs.clear()
        self.runs[key] = result
        return result

    def _cover(self, node, a, b, lo, hi, state):
        # The tree stores just the most recently used incoming state per node.
        width = self.width
        whole = lo == a * width and (hi == b * width or hi == self.n)
        if whole:
            hit = self.tree.get(node)
            if hit is not None and hit[0] == state:
                return hit[1]
        if hi - lo <= width:
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        else:
            m = (a + b) // 2
            mid = m * width
            if hi <= mid:
                result = self._cover(2 * node, a, m, lo, hi, state)
            elif lo >= mid:
                result = self._cover(2 * node + 1, m, b, lo, hi, state)
            else:
                q, left = self._cover(2 * node, a, m, lo, mid, state)
                r, right = self._cover(2 * node + 1, m, b, mid, hi, q)
                result = r, self.join(left, right)
        if whole:
            self.tree[node] = state, result
        return result

    def _range(self, lo, hi):
        w = self.tile
        first = (lo + w - 1) // w
        last = hi // w - 1
        levels = self.cuts
        join = self.join
        if first == last:
            value = levels[0][first]
        else:
            layer = levels[(first ^ last).bit_length() - 1]
            value = join(layer[first], layer[last])
        start, end = first * w, (last + 1) * w
        if lo < start:
            value = join(self.scan(tuple(self.data[lo:start]), lo, 0)[1], value)
        if end < hi:
            value = join(value, self.scan(tuple(self.data[end:hi]), end, 0)[1])
        return 0, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.zero
        key = lo, hi, state
        found = self.answers.get(key)
        if found is not None:
            return found
        size = hi - lo
        if size == self.n or not self.stateless:
            result = self._cover(1, 0, self.blocks, lo, hi, state)
        elif size < self.tile * 2:
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        else:
            if self.cuts is None:
                self.work += size
                if self.work >= 2 * self.n:
                    self.cuts = _cuts(self.data, self.tile, self.scan, self.join)
            if self.cuts is None:
                result = self.scan(tuple(self.data[lo:hi]), lo, state)
            else:
                result = self._range(lo, hi)
        if len(self.answers) >= 128:
            self.answers.clear()
        self.answers[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            self.data[pos] = value
            dirty.add(pos // self.width)
            graph = self.graphs.pop(pos, None)
            if graph is not None:
                self.edge_count -= len(graph[0])
        if not dirty:
            return
        self.runs.clear()
        self.answers.clear()
        self.work = 0
        self.cuts = None
        if 2 * len(dirty) >= self.blocks:
            self.tree.clear()
        elif self.tree:
            for block in dirty:
                node, a, b = 1, 0, self.blocks
                while True:
                    self.tree.pop(node, None)
                    if b - a == 1:
                        break
                    mid = (a + b) // 2
                    if block < mid:
                        node, b = node * 2, mid
                    else:
                        node, a = node * 2 + 1, mid


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
