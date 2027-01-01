"""Ordered reductions with shared cycle products and interval anchors."""


class _Cycle:
    """One chosen starting point for every rotation of a closed walk."""

    __slots__ = "states", "prefix", "bits", "period", "products"

    def __init__(self, states, edges, empty, join):
        self.states = states
        prefix = [empty, edges[states[0]][1]]
        for s in states[1:]:
            prefix.append(join(prefix[-1], edges[s][1]))
        self.prefix = prefix
        self.bits = [prefix[-1]]
        self.period = (0, 1) if prefix[-1] is empty else None
        self.products = {}

    def power(self, n, join):
        # All factors here are powers of the SAME ordered cycle product.
        memo = self.products
        if n in memo:
            return memo[n]
        bits = self.bits
        while self.period is None and len(bits) < n.bit_length():
            x = bits[-1]
            y = join(x, x)
            if y is x:
                t = 1 << (len(bits) - 1)
                self.period = t, t       # C^(2t) = C^t
            elif y is self.prefix[0]:
                self.period = 0, 1 << len(bits)
            else:
                bits.append(y)
        if self.period is not None:
            first, step = self.period
            if n >= first:
                n = first + (n - first) % step
            if n == 0:
                return self.prefix[0]
        if n & (n - 1) == 0:
            return bits[n.bit_length() - 1]

        # Cache only demanded four-bit windows and recent whole exponents.
        if len(memo) >= 256:
            memo.clear()
        left = n
        result = self.prefix[0]
        while left:
            shift = (left.bit_length() - 1) & ~3
            window = (left >> shift) << shift
            if window in memo:
                part = memo[window]
            else:
                k = window.bit_length() - 1
                part = bits[k]
                mask = window ^ (1 << k)
                while mask:
                    k = mask.bit_length() - 1
                    part = join(part, bits[k])
                    mask ^= 1 << k
                memo[window] = part
            result = part if left == n else join(result, part)
            left ^= window
        memo[n] = result
        return result


class _Action:
    """A partial functional graph for one item at one absolute position."""

    __slots__ = "piece", "index", "edges", "routes", "answers", "fragments", "probe"

    def __init__(self, item, index):
        self.piece = (item,)
        self.index = index
        self.edges = {}
        self.routes = {}
        self.answers = {}
        self.fragments, self.probe = {}, {}

    def _edge(self, s, scan):
        pair = self.edges.get(s)
        if pair is None:
            pair = self.edges[s] = scan(self.piece, self.index, s)
        return pair

    def _partial(self, s, count, scan, join):
        # A request stopping before the anchor cannot subtract a suffix.
        # Share complete dyadic fragments of these short walks instead.
        if count == 1:
            return self._edge(s, scan)
        key = s, count
        hit = self.fragments.get(key)
        if hit is not None:
            return hit
        split = 1 << ((count - 1).bit_length() - 1)
        s, x = self._partial(s, split, scan, join)
        s, y = self._partial(s, count - split, scan, join)
        pair = s, join(x, y)
        if 2 * split == count:
            self.fragments[key] = pair
        return pair

    def discover(self, start, count, scan, join, empty):
        edges, routes = self.edges, self.routes
        seen, path = {}, []
        s = start
        while count and s not in routes and s not in seen:
            seen[s] = len(path)
            path.append(s)
            if s not in edges:
                edges[s] = scan(self.piece, self.index, s)
            s = edges[s][0]
            count -= 1
        if s in seen:
            pivot = seen[s]
            ring = _Cycle(path[pivot:], edges, empty, join)
            routes[s] = (0, empty, ring, ring.prefix[-1] is empty)
            self._attach(path[pivot + 1:], routes[s], join, rotation=True)
            path = path[:pivot]
        elif s not in routes or count < routes[s][0]:
            return None
        self._attach(path, routes[s], join)
        return routes[start]

    def _attach(self, path, route, join, rotation=False):
        distance, value, ring, fixed = route
        # A fixed suffix remains fixed after any left extension. Test
        # transient paths on demand. All rotations share the ring powers.
        if not fixed and not rotation:
            fixed = None
        for s in reversed(path):
            edge = self.edges[s][1]
            value = join(edge, value) if distance else edge
            distance += 1
            self.routes[s] = distance, value, ring, fixed

    def run(self, s, count, scan, join, empty):
        if count == 1:
            return self._edge(s, scan)
        key = s, count
        found = self.answers.get(key)
        if found is not None:
            return found
        route = self.routes.get(s)
        if route is None:
            trail = self.probe.get(s)
            threshold = 4 if trail is None else trail[0]
            if count >= threshold:
                route = self.discover(s, count, scan, join, empty)
                threshold = 2 * count
        if route is None:
            # Extend an open walk from its old endpoint. Probe for closure
            # geometrically even when the requested lengths grow slowly.
            if trail is not None and count > trail[1]:
                _, old, q, prefix = trail
                s, rest = self._partial(q, count - old, scan, join)
                value = join(prefix, rest)
            else:
                s, value = self._partial(s, count, scan, join)
            if trail is None or count > trail[1]:
                self.probe[key[0]] = threshold, count, s, value
        elif count < route[0]:
            s, value = self._partial(s, count, scan, join)
        else:
            distance, value, ring, fixed = route
            turns, rest = divmod(count - distance, len(ring.states))
            if turns and fixed is None:
                once = join(value, ring.prefix[-1])
                fixed = once is value
                self.routes[s] = distance, value, ring, fixed
                if turns == 1:
                    value, turns = once, 0
            s = ring.states[rest]
            if turns and not fixed:
                bulk = ring.power(turns, join)
                if bulk is not empty:
                    value = bulk if value is empty else join(value, bulk)
            if rest:
                end = ring.prefix[rest]
                value = end if value is empty else join(value, end)
        if len(self.answers) == 256:
            self.answers.clear()
        answer = self.answers[key] = s, value
        return answer


class _Engine:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.base, self.data = base, items
        self.scan, self.join, self.empty = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (len(items) + width - 1) // width
        self.size = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.actions, self.nodes, self.anchors, self.recent = {}, {}, {}, {}
        self.dirty = set()
        self.dynamic = False
        self.fallback = None

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.empty
        action = self.actions.get(index)
        if action is None:
            if len(self.actions) == 512:
                self.actions.clear()
            action = self.actions[index] = _Action(self.data[index], index)
        return action.run(state, count, self.scan, self.join, self.empty)

    def _raw(self, lo, hi):
        return self.scan(tuple(self.data[lo:hi]), lo, 0)

    def _node(self, index):
        table = self.nodes
        pair = table.get(index)
        if pair is not None:
            return pair
        if index >= self.size:
            lo = (index - self.size) * self.width
            pair = self._raw(lo, lo + self.width)
        else:
            a = self._node(index * 2)
            half = self.size >> index.bit_length()
            if (index * 2 + 1) * half < self.size + self.blocks:
                b = self._node(index * 2 + 1)
                pair = 0, self.join(a[1], b[1])
            else:
                pair = a
        table[index] = pair
        return pair

    def _refresh(self):
        # A materialized parent always has every nonempty child. Stop
        # propagation as soon as that parent's old value survives by identity.
        nodes, changed = self.nodes, self.dirty
        self.dirty = set()
        while changed:
            parents = set()
            for index in changed:
                if index >= self.size:
                    lo = (index - self.size) * self.width
                    new = self._raw(lo, lo + self.width)
                else:
                    a = nodes[2 * index]
                    b = nodes.get(2 * index + 1)
                    new = a if b is None else (0, self.join(a[1], b[1]))
                if nodes[index][1] is not new[1]:
                    nodes[index] = new
                    if index // 2 in nodes:
                        parents.add(index // 2)
            changed = parents

    def _blocks(self, lo, hi):
        if self.dirty:
            self._refresh()
        if lo == 0 and hi == self.blocks:
            return self._node(1)[1]
        if hi == lo + 1:
            return self._node(self.size + lo)[1]
        if self.dynamic:
            # Decompose into maximal aligned spans, strictly left to right.
            first = lo
            while lo < hi:
                span = 1 << ((hi - lo).bit_length() - 1)
                if lo:
                    span = min(span, lo & -lo)
                part = self._node((self.size + lo) // span)[1]
                result = part if lo == first else self.join(result, part)
                lo += span
            return result

        # Static queries crossing a common midpoint can share both arms.
        shift = (lo ^ (hi - 1)).bit_length() - 1
        mid = ((hi - 1) >> shift) << shift
        arms = self.anchors.get(mid)
        if arms is None:
            pivot = self.size + mid
            arms = self.anchors[mid] = ([self._node(pivot - 1)[1]],
                                        [self._node(pivot)[1]])
        left, right = arms
        while len(left) < mid - lo:
            x = self._node(self.size + mid - len(left) - 1)[1]
            left.append(self.join(x, left[-1]))
        while len(right) < hi - mid:
            x = self._node(self.size + mid + len(right))[1]
            right.append(self.join(right[-1], x))
        return self.join(left[mid - lo - 1], right[hi - mid - 1])

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.empty
        if self.states != 1:
            if self.fallback is None:
                self.fallback = self.base(tuple(self.data), self.scan, self.join,
                                          self.empty, width=self.width, states=self.states)
            return self.fallback.query(lo, hi, state)
        key = lo, hi
        cached = self.recent.get(key)
        if cached is not None:
            return cached
        w = self.width
        if hi - lo < 2 * w:
            result = self._raw(lo, hi)
        else:
            a = (lo + w - 1) // w
            b = self.blocks if hi == len(self.data) else hi // w
            value = self._blocks(a, b)
            if lo != a * w:
                value = self.join(self._raw(lo, a * w)[1], value)
            if hi > b * w:
                value = self.join(value, self._raw(b * w, hi)[1])
            result = 0, value
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        if self.fallback is not None:
            self.fallback.replace(edits)
        changed = False
        for i, value in dict(edits).items():
            if self.data[i] is value:
                continue
            if not changed:
                changed = self.dynamic = True
                self.recent.clear()
                self.anchors.clear()
                if type(self.data) is tuple:
                    self.data = list(self.data)
            self.data[i] = value
            self.actions.pop(i, None)
            leaf = self.size + i // self.width
            if leaf // 2 in self.nodes:
                self.dirty.add(leaf)
            else:
                self.nodes.pop(leaf, None)


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
