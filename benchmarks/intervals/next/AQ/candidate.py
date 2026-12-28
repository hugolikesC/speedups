"""Lazy interval evaluation with local admission and shared orbit summaries."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Recent:
    """An entry survives a generation change if it gets used again."""

    __slots__ = ("young", "old")

    def __init__(self):
        self.young = {}
        self.old = {}

    def get(self, key):
        result = self.young.get(key)
        if result is None:
            result = self.old.get(key)
            if result is not None:
                self.put(key, result)
        return result

    def put(self, key, result):
        if len(self.young) == 128:
            self.old, self.young = self.young, {}
        self.young[key] = result


class _Orbit:
    """One rotation of an entire cycle, shared by all entering phases."""

    __slots__ = ("ring", "prefix", "powers", "group", "head")

    def __init__(self, ring, prefix):
        self.ring = ring
        self.prefix = prefix
        self.powers = [prefix[-1]]
        self.group = 0
        self.head = prefix[0]

    def _bits(self, n, join):
        i = n.bit_length() - 1
        result = self.powers[i]
        n ^= 1 << i
        while n:
            i = n.bit_length() - 1
            result = join(result, self.powers[i])
            n ^= 1 << i
        return result

    def loops(self, n, join):
        # Consecutive calls entering different phases often need almost
        # the same number of turns. Save one complete group prefix.
        powers = self.powers
        while len(powers) < n.bit_length():
            powers.append(join(powers[-1], powers[-1]))
        if n < 64:
            return self._bits(n, join)
        group = n & -64
        if group != self.group:
            self.head = self._bits(group, join)
            self.group = group
        rem = n - group
        result = self.head
        while rem:
            i = rem.bit_length() - 1
            result = join(result, powers[i])
            rem ^= 1 << i
        return result


class _Atom:
    """A partial functional graph for one absolute position."""

    __slots__ = ("edges", "routes", "recent", "walk")

    def __init__(self):
        self.edges = {}
        self.routes = {}
        self.recent = _Recent()
        self.walk = None

    def _connect(self, here, seen, prefix, unit, join):
        # The first repeated state is the anchor. All ways into this
        # component share the full-loop powers and the outgoing prefixes.
        path = tuple(seen)
        if here in seen:
            start = seen[here]
            ring = path[start:]
            if start:
                sums = [unit]
                for s in ring:
                    sums.append(join(sums[-1], self.edges[s][1]))
            else:
                sums = [pair[1] for pair in prefix]
            self.routes[here] = 0, unit, _Orbit(ring, sums)

        distance, tail, orbit = self.routes[here]
        for s in reversed(path):
            if s == here:
                distance, tail = 0, unit
            else:
                tail = join(self.edges[s][1], tail) if distance else self.edges[s][1]
                distance += 1
                self.routes[s] = distance, tail, orbit

    def run(self, index, item, state, count, scan, join, unit):
        edges = self.edges
        if count == 1:
            pair = edges.get(state)
            if pair is None:
                pair = edges[state] = scan((item,), index, state)
            return pair
        key = state, count
        result = self.recent.get(key)
        if result is not None:
            return result

        route = self.routes.get(state)
        if route is None or count < route[0]:
            # Keep one interrupted walk per item. Varying prefix lengths
            # from the same start pay for each traversed edge just once.
            if self.walk is not None and self.walk[0] == state:
                _, seen, prefix = self.walk
            else:
                seen, prefix = {}, [(state, unit)]
            here, total = prefix[-1]
            while len(prefix) <= count:
                edge = edges.get(here)
                if edge is None:
                    edge = edges[here] = scan((item,), index, here)
                seen[here] = len(prefix) - 1
                here, value = edge
                total = value if len(prefix) == 1 else join(total, value)
                prefix.append((here, total))
                if route is None and (here in seen or here in self.routes):
                    self._connect(here, seen, prefix, unit, join)
                    route = self.routes[state]
                    if count >= route[0]:
                        self.walk = None
                        break
            else:
                self.walk = state, seen, prefix
                result = prefix[count]
                self.recent.put(key, result)
                return result

        distance, total, orbit = route
        turns, rest = divmod(count - distance, len(orbit.ring))
        if turns:
            loops = orbit.loops(turns, join)
            total = join(total, loops) if distance else loops
        if rest:
            total = join(total, orbit.prefix[rest])
        state = orbit.ring[rest]
        result = state, total
        self.recent.put(key, result)
        return result


class _Engine:
    __slots__ = ("data", "n", "scan", "join", "unit", "width", "single",
                 "blocks", "base", "nodes", "cuts", "answers", "atoms",
                 "dense", "whole", "edited", "started")

    def __init__(self, items, scan, join, unit, width, states):
        self.data, self.n, self.edited = items, len(items), False
        self.scan, self.join, self.unit = scan, join, unit
        self.width, self.single = width, states == 1
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << (max(1, self.blocks) - 1).bit_length()
        self.clear()

    def clear(self):
        self.nodes, self.cuts = {}, {}
        self.answers, self.atoms = _Recent(), _Recent()
        self.whole = None
        self.dense = False
        self.started = False

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        atom = self.atoms.get(index)
        if atom is None:
            atom = _Atom()
            self.atoms.put(index, atom)
        return atom.run(index, self.data[index], state, count,
                        self.scan, self.join, self.unit)

    def _node(self, node, state):
        slot = self.nodes.get(node)
        if slot is not None:
            if self.single:
                return slot
            pair = slot.get(state)
            if pair is not None:
                return pair

        base = self.base
        if node >= base:
            off = (node - base) * self.width
            pair = self.scan(tuple(self.data[off:off + self.width]), off, state)
        else:
            right = 2 * node + 1
            pair = self._node(right - 1, state)
            # Right child may start beyond the clipped last leaf.
            if right * (base >> node.bit_length()) < base + self.blocks:
                end, value = self._node(right, pair[0])
                pair = end, self.join(pair[1], value)
        if self.single:
            self.nodes[node] = pair
        elif slot is None:
            self.nodes[node] = {state: pair}
        else:
            slot[state] = pair
        return pair

    def _middle(self, start, stop, state):
        # Canonical aligned pieces, visited strictly left to right.
        here, end = self.base + start, self.base + stop
        pair = None
        while here < end:
            span = here & -here
            if span > end - here:
                span = 1 << ((end - here).bit_length() - 1)
            part = self._node(here >> (span.bit_length() - 1), state)
            state = part[0]
            pair = part if pair is None else (state, self.join(pair[1], part[1]))
            here += span
        return pair

    def _root(self):
        if self.dense or self.blocks <= 1:
            return self.scan(tuple(self.data), 0, 0)
        if not self.started and not self.nodes and self.base > 4:
            # Pay for at most four initial pieces. Only a damaged or
            # subdivided quarter needs to expand to its individual leaves.
            stride = (self.base // 4) * self.width
            for i, off in enumerate(range(0, self.n, stride), 4):
                part = tuple(self.data[off:off + stride])
                self.nodes[i] = self.scan(part, off, 0)
        self.started = True
        return self._node(1, 0)

    def _crossing(self, start, stop):
        # Each split earns one cell per avoidable join. A cold or suddenly
        # much wider span uses the tree until both sides can be paid for.
        height = (start ^ (stop - 1)).bit_length() - 1
        mid = ((stop - 1) >> height) << height
        a, b = mid - start, stop - mid
        key = (self.base + mid) >> (height + 1)
        record = self.cuts.get(key)
        if record is None:
            record = self.cuts[key] = [mid, [], [], 0]
        _, left, right, credit = record
        if len(left) >= a and len(right) >= b:
            return 0, self.join(left[a - 1], right[b - 1])
        need = max(0, a - len(left)) + max(0, b - len(right))
        credit = min(2 << height, credit + a.bit_count() + b.bit_count() - 2)
        if credit < need:
            record[3] = credit
            return self._middle(start, stop, 0)
        record[3] = credit - need
        while len(left) < a:
            value = self._node(self.base + mid - len(left) - 1, 0)[1]
            left.append(self.join(value, left[-1]) if left else value)
        while len(right) < b:
            value = self._node(self.base + mid + len(right), 0)[1]
            right.append(self.join(right[-1], value) if right else value)
        return 0, self.join(left[a - 1], right[b - 1])

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.unit
        if lo == 0 and hi == self.n and self.single:
            if self.whole is None:
                self.whole = self._root()
            return self.whole

        key = lo, hi, state
        pair = self.answers.get(key)
        if pair is not None:
            return pair
        width = self.width
        if hi - lo < 2 * width:
            pair = self.scan(tuple(self.data[lo:hi]), lo, state)
        else:
            start, stop = (lo + width - 1) // width, hi // width
            u, v = start * width, stop * width
            if lo < u:
                state, lead = self.scan(tuple(self.data[lo:u]), lo, state)
            if self.single and stop - start >= 4:
                pair = self._crossing(start, stop)
            else:
                pair = self._middle(start, stop, state)
            if lo < u:
                pair = pair[0], self.join(lead, pair[1])
            if v < hi:
                end, tail = self.scan(tuple(self.data[v:hi]), v, pair[0])
                pair = end, self.join(pair[1], tail)
        self.answers.put(key, pair)
        return pair

    def replace(self, edits):
        if not edits:
            return
        if not self.edited:
            self.data = list(self.data)
            self.edited = True
        data, atoms, width = self.data, self.atoms, self.width
        repeated = bool(atoms.young or atoms.old)
        dirty = set()
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            dirty.add(i // width)
            if repeated:
                atoms.young.pop(i, None)
                atoms.old.pop(i, None)
        if not dirty:
            return
        self.whole = None
        if self.answers.young:
            self.answers = _Recent()
        self.dense = 2 * len(dirty) >= self.blocks
        if self.dense:
            self.nodes.clear()
            self.cuts.clear()
            self.started = False
            return
        if not self.nodes and not self.cuts:
            return
        for block in dirty:
            node = self.base + block
            while node:
                self.nodes.pop(node, None)
                if self.cuts:
                    record = self.cuts.get(node)
                    if record is not None:
                        mid, left, right, _ = record
                        if block < mid:
                            del left[mid - block - 1:]
                        else:
                            del right[block - mid:]
                node >>= 1
