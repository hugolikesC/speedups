"""Online interval evaluation using only positions, input states and edit locality."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.zero = identity
        self.width = width
        self.block_count = (len(items) + width - 1) // width
        self.single = states == 1
        self.clear()

    def clear(self):
        self.last = self.answer = self.tree = None
        self.dirty = set()
        self.recent = {}
        self.pivots = {}
        self.blocks = {}
        self.spans = {}
        self.orbits = {}
        self.runs = {}

    def _raw(self, lo, hi, state=0):
        data = self.data
        if type(data) is tuple:
            return self.scan(data[lo:hi], lo, state)
        if lo == 0 and hi == len(data):
            return self.scan(tuple(data), 0, state)
        return self.scan(tuple(data[lo:hi]), lo, state)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.zero
        key = lo, hi, state
        old = self.last
        dirty = self.dirty
        if old == key and not dirty:
            return self.answer

        reply = self.recent.get(key)
        if reply is None:
            if old == key and self.single:
                count = (hi - lo + self.width - 1) // self.width
                if 2 * len(dirty) <= count:
                    reply = self._repair(lo, hi, count)
                else:
                    self.tree = None
                    reply = self._raw(lo, hi)
            elif old and not dirty and old[0] == lo and old[2] == state and old[1] < hi:
                q, value = self._raw(old[1], hi, self.answer[0])
                reply = q, self.join(self.answer[1], value)
            elif old and not dirty and self.single and old[1] == hi and lo < old[0]:
                left = self._raw(lo, old[0])[1]
                reply = 0, self.join(left, self.answer[1])
            elif hi - lo >= 2 * self.width:
                reply = self._crossing(lo, hi, state)
            else:
                reply = self._raw(lo, hi, state)
            if len(self.recent) >= 1024:
                self.recent.clear()
            self.recent[key] = reply

        if old != key:
            self.tree = None
        dirty.clear()
        self.last, self.answer = key, reply
        return reply

    def _repair(self, lo, hi, count):
        # Only for a recurring single-state interval with sparse edits.
        w, join = self.width, self.join
        size = 1 << (count - 1).bit_length()
        tree = self.tree
        if tree is None:
            tree = [self.zero] * (2 * size)
            for b in range(count):
                i = lo + b * w
                tree[size + b] = self._raw(i, min(i + w, hi))[1]
            begin, end = size, size + count
            while begin > 1:
                for i in range(begin, end - 1, 2):
                    tree[i >> 1] = join(tree[i], tree[i + 1])
                if end & 1:
                    tree[end >> 1] = tree[end - 1]
                begin, end = begin >> 1, (end + 1) >> 1
            self.tree = tree
        else:
            parents = set()
            for b in self.dirty:
                i = lo + b * w
                value = self._raw(i, min(i + w, hi))[1]
                node = size + b
                if value is not tree[node]:
                    tree[node] = value
                    parents.add(node >> 1)
            while len(parents) > 1:
                level, parents = parents, set()
                for i in level:
                    value = join(tree[2 * i], tree[2 * i + 1])
                    if value is not tree[i]:
                        tree[i] = value
                        parents.add(i >> 1)
            if parents:
                i = parents.pop()
                while i:
                    value = join(tree[2 * i], tree[2 * i + 1])
                    if value is tree[i]:
                        break
                    tree[i] = value
                    i >>= 1
        return 0, tree[1]

    def _block(self, b, state=0):
        hit = self.blocks.get(b)
        if hit is None or hit[0] != state:
            pos = b * self.width
            hit = self.blocks[b] = state, self._raw(pos, pos + self.width, state)
        return hit[1]

    def _balanced(self, start, end, state):
        # Each aligned internal segment is uniquely named by its midpoint.
        if end == start + 1:
            return self._block(start, state)
        last = end - 1
        half = 1 << ((start ^ last).bit_length() - 1)
        mid = last & -half
        aligned = end - start == 2 * half
        if aligned:
            hit = self.spans.get(mid)
            if hit is not None and hit[0] == state:
                return hit[1]
        q, left = self._balanced(start, mid, state)
        r, right = self._balanced(mid, end, q)
        reply = r, self.join(left, right)
        if aligned:
            self.spans[mid] = state, reply
        return reply

    def _crossing(self, lo, hi, state):
        # The most significant differing block bit gives one interior cut.
        w = self.width
        a, b = lo // w, (hi - 1) // w
        mid = b & -(1 << ((a ^ b).bit_length() - 1))
        arms = self.pivots.get(mid, 0)
        if type(arms) is int:
            # Require at least two scan lengths of prior demand at this cut.
            if arms < 2 * (hi - lo):
                self.pivots[mid] = arms + hi - lo
                return self._raw(lo, hi, state)
            arms = self.pivots[mid] = ([self.zero], [self.zero]) if self.single else None

        first, end = (lo + w - 1) // w, hi // w
        if first * w > lo:
            state, prefix = self._raw(lo, first * w, state)
        if arms is None:
            state, value = self._balanced(first, end, state)
        else:
            value = self._extend(arms, mid, mid - first, end - mid)
        if first * w > lo:
            value = self.join(prefix, value)
        if end * w < hi:
            state, suffix = self._raw(end * w, hi, state)
            value = self.join(value, suffix)
        return state, value

    def _extend(self, arms, mid, nl, nr):
        left, right = arms
        join = self.join
        while len(left) <= nl:
            value = self._block(mid - len(left))[1]
            left.append(value if len(left) == 1 else join(value, left[-1]))
        while len(right) <= nr:
            value = self._block(mid + len(right) - 1)[1]
            right.append(value if len(right) == 1 else join(right[-1], value))
        if not nl:
            return right[nr]
        if not nr:
            return left[nl]
        return join(left[nl], right[nr])

    def _invalidate(self, block):
        # Only one cut of each scale can cover this block. Trim just the
        # contaminated arm, retaining all segments that stop before it.
        half = 1
        while half < self.block_count:
            mid = (block & -(2 * half)) + half
            self.spans.pop(mid, None)
            arms = self.pivots.get(mid)
            if type(arms) is tuple:
                arm, cut = ((arms[0], mid - block) if block < mid else
                            (arms[1], block - mid + 1))
                if len(arm) - cut > 2 * half.bit_length():
                    # Stop maintaining long chains near a changing cut.
                    self.pivots[mid] = None
                else:
                    del arm[cut:]
            half <<= 1

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, last = self.data, self.last
        changed = False
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            changed = True
            if last and last[0] <= i < last[1]:
                self.dirty.add((i - last[0]) // self.width)
            if self.orbits:
                self.orbits.pop(i, None)
            if self.blocks:
                block = i // self.width
                if self.blocks.pop(block, None) is not None:
                    self._invalidate(block)
        if changed:
            self.recent.clear()
            self.runs.clear()

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.zero
        key = index, count, state
        result = self.runs.get(key)
        if result is None:
            orbit = self.orbits.get(index)
            if orbit is None:
                if len(self.orbits) >= 32:
                    self.orbits.clear()
                orbit = self.orbits[index] = _Orbit(index, self.data[index], self.scan)
            result = orbit.run(state, count, self.join, self.zero)
            if len(self.runs) >= 2048:
                self.runs.clear()
            self.runs[key] = result
        return result


class _Orbit:
    """A deterministic graph at one fixed absolute offset."""

    def __init__(self, index, item, scan):
        self.index, self.piece, self.scan = index, (item,), scan
        self.edges = {}
        self.routes = {}

    def _trace(self, state, count, join, zero):
        path, at = [], {}
        edges, routes = self.edges, self.routes
        u = state
        while u not in routes and u not in at:
            if len(path) == count:
                return None
            at[u] = len(path)
            path.append(u)
            edge = edges.get(u)
            if edge is None:
                edge = edges[u] = self.scan(self.piece, self.index, u)
            u = edge[0]

        if u in routes:
            distance, tail, cycle = routes[u]
        else:
            # u starts a cycle. Its prefix table includes one entire lap.
            prefix = [(u, zero)]
            for v in path[at[u]:]:
                q, value = edges[v]
                if len(prefix) > 1:
                    value = join(prefix[-1][1], value)
                prefix.append((q, value))
            cycle = prefix, [prefix[-1][1]], {}
            distance, tail = 0, zero

        for v in reversed(path):
            if v == u:
                distance, tail = 0, zero
            else:
                value = edges[v][1]
                tail = join(value, tail) if distance else value
                distance += 1
            routes[v] = distance, tail, cycle
        return routes[state]

    def run(self, state, count, join, zero):
        route = self.routes.get(state)
        if route is None and count > 4:
            route = self._trace(state, count, join, zero)
        if route is None or count < route[0]:
            # Direct small runs, unfinished paths and stops before the anchor.
            edges = self.edges
            for i in range(count):
                pair = edges.get(state)
                if pair is None:
                    pair = edges[state] = self.scan(self.piece, self.index, state)
                state, value = pair
                total = join(total, value) if i else value
            return state, total

        distance, tail, (prefix, powers, laps) = route
        if count == distance:
            return prefix[0][0], tail
        turns, rest = divmod(count - distance, len(prefix) - 1)
        final, value = prefix[rest]
        if turns:
            if turns in laps:
                whole = laps[turns]
            else:
                bit = turns.bit_length() - 1
                while len(powers) <= bit:
                    powers.append(join(powers[-1], powers[-1]))
                whole = powers[bit]
                left = turns - (1 << bit)
                while left:
                    bit = left.bit_length() - 1
                    whole = join(whole, powers[bit])
                    left -= 1 << bit
                if len(laps) == 4:
                    laps.clear()
                laps[turns] = whole
            value = join(whole, value) if rest else whole
        return final, join(tail, value) if distance else value
