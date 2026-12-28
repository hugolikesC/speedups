"""Two-sided interval summaries and weighted orbits for repeated positions."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Orbit:
    """One fixed offset. Routes end at a canonical state of a cycle."""

    __slots__ = ("piece", "index", "edges", "routes")

    def __init__(self, item, index):
        self.piece = (item,)
        self.index = index
        self.edges = {}
        self.routes = {}

    def _link(self, path, end, join):
        distance, suffix, ring = self.routes[end]
        for q in reversed(path):
            value = self.edges[q][1]
            suffix = join(value, suffix) if distance else value
            distance += 1
            self.routes[q] = distance, suffix, ring

    def _discover(self, q, limit, scan, join, identity):
        path, at = [], {}
        edges, routes = self.edges, self.routes
        while q not in routes and q not in at:
            if len(path) == limit:
                return
            at[q] = len(path)
            path.append(q)
            edge = edges.get(q)
            if edge is None:
                edges[q] = edge = scan(self.piece, self.index, q)
            q = edge[0]
        if q in at:
            split = at[q]
            cycle = path[split:]
            del path[split:]
            # Prefixes from q, suffixes to q. Only this rotation is powered.
            prefixes = [identity, edges[q][1]]
            for t in cycle[1:]:
                prefixes.append(join(prefixes[-1], edges[t][1]))
            ring = cycle, prefixes, [prefixes[-1]], {}
            routes[q] = 0, identity, ring
            self._link(cycle[1:], q, join)
        self._link(path, q, join)

    def run(self, q, count, scan, join, identity):
        route = self.routes.get(q)
        if route is None and count > 3:
            self._discover(q, count, scan, join, identity)
            route = self.routes.get(q)

        if route is None or count < route[0]:
            # The request ends before the anchor, or no cycle was needed.
            edges = self.edges
            for i in range(count):
                edge = edges.get(q)
                if edge is None:
                    edges[q] = edge = scan(self.piece, self.index, q)
                q, part = edge
                value = join(value, part) if i else part
            return q, value

        distance, value, ring = route
        cycle, prefixes, powers, recent = ring
        turns, tail = divmod(count - distance, len(cycle))
        if turns:
            if turns in recent:
                middle = recent[turns]
            else:
                top = turns.bit_length() - 1
                while len(powers) <= top:
                    powers.append(join(powers[-1], powers[-1]))
                middle = powers[top]
                remaining = turns ^ (1 << top)
                while remaining:
                    bit = remaining.bit_length() - 1
                    middle = join(middle, powers[bit])
                    remaining ^= 1 << bit
                if len(recent) >= 8:
                    recent.clear()
                recent[turns] = middle
            value = join(value, middle) if distance else middle
        if tail:
            value = join(value, prefixes[tail]) if distance or turns else prefixes[tail]
        return cycle[tail], value


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan, self.join, self.identity = scan, join, identity
        self.width = width
        self.single = states == 1
        self.blocks = (len(items) + width - 1) // width
        self.root_size = 1 << max(0, self.blocks - 1).bit_length()
        self.cell_limit = max(8192, 4 * self.blocks)
        self.edge_limit = max(8192, states)
        self.clear()

    def clear(self):
        self.orbits = {}
        self.edge_count = 0
        self.run_cache = {}
        self.tree = {}
        self.cells = 0
        self.dense = False
        self.repair = False
        self._forget_ranges()

    def _forget_ranges(self):
        self.replies = {}
        self.left = {}
        self.right = {}
        self.prefix_count = 0

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        if count != 1:
            key = index, count, state
            pair = self.run_cache.get(key)
            if pair is not None:
                return pair
        orbit = self.orbits.get(index)
        if orbit is None:
            self.orbits[index] = orbit = _Orbit(self.data[index], index)
        if count == 1:
            pair = orbit.edges.get(state)
            if pair is not None:
                return pair
            pair = orbit.edges[state] = self.scan(orbit.piece, index, state)
            self.edge_count += 1
        else:
            before = len(orbit.edges)
            pair = orbit.run(state, count, self.scan, self.join, self.identity)
            self.edge_count += len(orbit.edges) - before
            if len(self.run_cache) >= 256:
                self.run_cache.clear()
            self.run_cache[key] = pair
        if self.edge_count > self.edge_limit:
            self.orbits.clear()
            self.edge_count = 0
        return pair

    def _raw(self, lo, hi, q):
        return self.scan(tuple(self.data[lo:hi]), lo, q)

    def _node(self, node, start, size, q):
        bucket = self.tree.get(node)
        if bucket is not None:
            if self.single:
                return bucket
            pair = bucket.get(q)
            if pair is not None:
                return pair
        if size == 1:
            lo = start * self.width
            pair = self._raw(lo, lo + self.width, q)
        else:
            half = size // 2
            pair = self._node(node * 2, start, half, q)
            if start + half < self.blocks:
                end, right = self._node(node * 2 + 1, start + half, half, pair[0])
                pair = end, self.join(pair[1], right)
        if self.single:
            self.tree[node] = pair
        elif bucket is None:
            self.tree[node] = {q: pair}
        else:
            bucket[q] = pair
        self.cells += 1
        return pair

    def _cover(self, first, stop, q):
        # After sparse changes, repair only affected subtrees. Choose the
        # nodes from both ends, then visit them in forward order.
        low, high = first + self.root_size, stop + self.root_size
        front, back = [], []
        size = 1
        while low < high:
            if low & 1:
                front.append((low, size))
                low += 1
            if high & 1:
                high -= 1
                back.append((high, size))
            size *= 2
            low //= 2
            high //= 2
        front.extend(reversed(back))
        for i, (node, size) in enumerate(front):
            q, part = self._node(node, node * size - self.root_size, size, q)
            total = self.join(total, part) if i else part
        return q, total

    def _suffix(self, first, pivot, q):
        left, join = self.left, self.join
        pending = []
        for i in range(first, pivot):
            key = pivot, i, q
            hit = left.get(key)
            if hit is not None:
                q, a = hit
                break
            q, part = self._node(self.root_size + i, i, 1, q)
            pending.append((key, part))
        else:
            key, a = pending.pop()
            left[key] = q, a
        # Only now do we know the entering state for every pending suffix.
        for key, part in reversed(pending):
            a = join(part, a)
            left[key] = q, a
        return q, a

    def _middle(self, first, stop, q):
        # Split at the binary boundary separating the two endpoints.
        last = stop - 1
        if first == last:
            return self._node(self.root_size + first, first, 1, q)
        shift = (first ^ last).bit_length() - 1
        pivot = (last >> shift) << shift
        suffix = self.left.get((pivot, first, q))
        q, a = suffix if suffix is not None else self._suffix(first, pivot, q)

        join = self.join
        key = pivot, q
        row = self.right.get(key)
        if row is None:
            self.right[key] = row = []
        need = stop - pivot
        if need > len(row):
            self.prefix_count += need - len(row)
            if row:
                q, b = row[-1]
            for i in range(pivot + len(row), stop):
                q, part = self._node(self.root_size + i, i, 1, q)
                b = join(b, part) if row else part
                row.append((q, b))
        end, b = row[need - 1]
        return end, join(a, b)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        pair = self.replies.get(key)
        if pair is not None:
            return pair
        w = self.width
        if hi - lo <= 2 * w:
            pair = self._raw(lo, hi, state)
        elif self.dense:
            self.dense = False
            pair = self._raw(lo, hi, state)
        elif lo == 0 and hi == len(self.data):
            pair = self._node(1, 0, self.root_size, state)
        else:
            first = (lo + w - 1) // w
            stop = hi // w
            if first * w != lo:
                state, edge = self._raw(lo, first * w, state)
            if self.repair:
                self.repair = False
                state, total = self._cover(first, stop, state)
            else:
                state, total = self._middle(first, stop, state)
            if first * w != lo:
                total = self.join(edge, total)
            if stop * w != hi:
                state, edge = self._raw(stop * w, hi, state)
                total = self.join(total, edge)
            pair = state, total

        if self.cells + len(self.left) + self.prefix_count > self.cell_limit:
            self._forget_ranges()
            if self.cells > self.cell_limit:
                self.tree.clear()
                self.cells = 0
        if len(self.replies) >= 128:
            self.replies.clear()
        self.replies[key] = pair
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
            dirty.add(i // self.width)
            old = self.orbits.pop(i, None)
            if old is not None:
                self.edge_count -= len(old.edges)
        if not dirty:
            return
        self.run_cache.clear()
        self._forget_ranges()
        self.dense = 2 * len(dirty) >= self.blocks
        self.repair = not self.dense
        if self.dense:
            self.tree.clear()
            self.cells = 0
        else:
            for block in dirty:
                node = self.root_size + block
                while node:
                    bucket = self.tree.pop(node, None)
                    if bucket is None:
                        break
                    self.cells -= 1 if self.single else len(bucket)
                    node //= 2
