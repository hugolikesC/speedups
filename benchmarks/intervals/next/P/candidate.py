"""On-demand interval folds with state, range and power certificates."""

from functools import reduce


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)


class _Tree:
    """A single-state span. Child contributions stay in left-to-right order."""

    __slots__ = ("levels",)

    def __init__(self, view, lo, hi):
        w, raw, join = view.width, view.raw, view.join
        row = [raw(i, min(i + w, hi), 0)[1] for i in range(lo, hi, w)]
        self.levels = [row]
        while len(row) > 1:
            it = iter(row)
            parents = [join(a, b) for a, b in zip(it, it)]
            if len(row) & 1:
                parents.append(row[-1])
            self.levels.append(parents)
            row = parents

    def repair(self, view, lo, hi, dirty):
        levels = self.levels
        w, raw, join = view.width, view.raw, view.join
        if len(dirty) == 1:
            i = next(iter(dirty))
            pos = lo + w * i
            _, value = raw(pos, min(pos + w, hi), 0)
            for row in levels:
                if value is row[i]:
                    break
                row[i] = value
                if i & 1:
                    value = join(row[i - 1], value)
                elif i + 1 < len(row):
                    value = join(value, row[i + 1])
                i >>= 1
            return

        row = levels[0]
        changed = []
        for i in sorted(dirty):
            pos = lo + w * i
            _, x = raw(pos, min(pos + w, hi), 0)
            if x is not row[i]:
                row[i] = x
                changed.append(i)
        for parents in levels[1:]:
            if not changed:
                break
            up = []
            last = -1
            for child in changed:
                i = child >> 1
                if i == last:
                    continue
                last = i
                j = i << 1
                x = row[j]
                if j + 1 < len(row):
                    x = join(x, row[j + 1])
                if x is not parents[i]:
                    parents[i] = x
                    up.append(i)
            changed, row = up, parents


class _Branch:
    """Keep untouched stateful spans whole. Split only paths to edits."""

    __slots__ = ("lo", "hi", "memo", "last", "left", "right")

    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi
        self.memo = {}
        self.last = self.left = self.right = None

    def touch(self, pos, w):
        self.memo.clear()
        if self.hi - self.lo > w:
            if self.left is None:
                count = (self.hi - self.lo + w - 1) // w
                mid = self.lo + (count // 2) * w
                self.left = _Branch(self.lo, mid)
                self.right = _Branch(mid, self.hi)
            child = self.left if pos < self.right.lo else self.right
            child.touch(pos, w)

    def run(self, view, state):
        pair = self.memo.get(state)
        if pair is not None:
            return pair
        if self.left is None:
            pair = view.raw(self.lo, self.hi, state)
        else:
            q, a = self.left.run(view, state)
            r, b = self.right.run(view, q)
            old = self.last
            if old and a is old[0] and b is old[1]:
                x = old[2]
            else:
                x = view.join(a, b)
                self.last = a, b, x
            pair = r, x
        if len(self.memo) == 8:
            self.memo.clear()
        self.memo[state] = pair
        return pair


class _Cuts:
    """Disjoint sparse table, populated outward from requested cuts."""

    __slots__ = ("leaves", "rows", "arms")

    def __init__(self):
        self.leaves = {}
        self.rows = {}
        self.arms = {}

    def side(self, view, mid, end, state):
        key = mid, end, state
        hit = self.arms.get(key)
        if hit is not None:
            return hit
        w, join = view.width, view.join
        pivot = mid * w
        left = end < pivot
        if not view.single:
            # A prefix can change the input state of every subsequent block.
            hit = view.raw(end, pivot, state) if left else view.raw(pivot, end, state)
        else:
            count, edge = divmod(abs(pivot - end), w)
            rows = self.rows.get(mid)
            if rows is None:
                self.rows[mid] = rows = ([], [])
            row = rows[left]
            while len(row) < count:
                b = mid - len(row) - 1 if left else mid + len(row)
                pair = self.leaves.get(b)
                if pair is None:
                    self.leaves[b] = pair = view.raw(b * w, (b + 1) * w, 0)
                x = pair[1]
                if row:
                    x = join(x, row[-1]) if left else join(row[-1], x)
                row.append(x)
            if edge:
                x = view.raw(end, end + edge, 0)[1] if left else view.raw(end - edge, end, 0)[1]
                if count:
                    inner = row[count - 1]
                    x = join(x, inner) if left else join(inner, x)
            else:
                x = row[count - 1]
            hit = 0, x
        if len(self.arms) == 1024:
            self.arms.clear()
        self.arms[key] = hit
        return hit

    def query(self, view, lo, hi, state):
        # The highest differing block bit selects a boundary strictly inside.
        a, b = lo // view.width, (hi - 1) // view.width
        shift = (a ^ b).bit_length() - 1
        mid = (b >> shift) << shift
        q, left = self.side(view, mid, lo, state)
        q, right = self.side(view, mid, hi, q)
        return q, view.join(left, right)


class _Cycle:
    """Rotate every starting point to one shared cycle boundary."""

    __slots__ = ("path", "values", "period", "prefix", "suffix", "powers", "stable", "digits")

    def __init__(self, path, values):
        self.path = path
        self.values = values
        self.period = len(values)
        self.prefix = []
        self.suffix = []
        self.powers = []
        self.stable = False
        self.digits = {}

    def tail(self, n, join):
        row = self.suffix
        while len(row) < n:
            x = self.values[-1 - len(row)]
            row.append(join(x, row[-1]) if row else x)
        return row[n - 1]

    def power(self, n, join):
        # An unchanged square certifies all higher squares by induction.
        p = self.powers
        if not p:
            p.append(self.tail(self.period, join))
        while not self.stable and len(p) < n.bit_length():
            x = join(p[-1], p[-1])
            if x is p[-1]:
                self.stable = True
                break
            p.append(x)
        if n.bit_length() > len(p):
            # Keep lower powers even if the high power has stabilized.
            bit = 1 << (len(p) - 1)
            n = bit | (n & (bit - 1))
        if n & (n - 1) == 0:
            return p[n.bit_length() - 1]

        # Cache only requested four-bit groups, at most 15 per position.
        first = True
        while n:
            shift = ((n & -n).bit_length() - 1) & ~3
            mask = n & (15 << shift)
            n -= mask
            if mask in self.digits:
                x = self.digits[mask]
            else:
                bits = mask
                x = p[bits.bit_length() - 1]
                bits ^= 1 << (bits.bit_length() - 1)
                while bits:
                    j = bits.bit_length() - 1
                    x = join(x, p[j])
                    bits ^= 1 << j
                self.digits[mask] = x
            total = x if first else join(total, x)
            first = False
        return total

    def answer(self, i, n, join):
        if i:
            span = self.period - i
            if n < span:
                return self.path[i + n], reduce(join, self.values[i:i + n])
            head = self.tail(span, join)
            if n == span:
                return self.path[0], head
            n -= span
        rounds, extra = divmod(n, self.period)
        if rounds:
            value = self.power(rounds, join)
        if extra:
            row = self.prefix
            while len(row) < extra:
                x = self.values[len(row)]
                row.append(join(row[-1], x) if row else x)
            value = join(value, row[extra - 1]) if rounds else row[extra - 1]
        if i:
            value = join(head, value)
        return self.path[extra], value


class _Atom:
    __slots__ = ("edges", "recent", "routes")

    def __init__(self):
        self.edges = {}
        self.recent = {}
        self.routes = {}

    def walk(self, view, index, count, state):
        edges, join, routes = self.edges, view.join, self.routes
        route = routes.get(state)
        if route is None and count > 6:
            seen, costs = {}, []
            q = state
            while len(costs) < count:
                route = routes.get(q)
                if route is not None:
                    break
                if q in seen:
                    j = seen[q]
                    cycle = _Cycle(list(seen)[j:], costs[j:])
                    for k, member in enumerate(cycle.path):
                        routes[member] = 0, None, cycle, k
                    route = routes[q]
                    break
                seen[q] = len(costs)
                edge = edges.get(q)
                if edge is None:
                    edges[q] = edge = view.scan((view.data[index],), index, q)
                q, x = edge
                costs.append(x)
            else:
                return q, reduce(join, costs)

            # A new stem can reach an earlier stem or any rotation of a cycle.
            d, head, cycle, k = route
            for s in reversed(seen):
                if s in routes:
                    continue
                x = edges[s][1]
                head = join(x, head) if d else x
                d += 1
                routes[s] = d, head, cycle, k
            route = routes[state]

        if route is not None:
            d, head, cycle, k = route
            if count == d:
                return cycle.path[k], head
            if count > d:
                q, x = cycle.answer(k, count - d, join)
                return (q, join(head, x)) if d else (q, x)

        # No long walk needed or the request ends strictly inside a stem.
        values = []
        for _ in range(count):
            pair = edges.get(state)
            if pair is None:
                edges[state] = pair = view.scan((view.data[index],), index, state)
            state, x = pair
            values.append(x)
        return state, reduce(join, values)


class _View:
    __slots__ = ("data", "scan", "join", "identity", "width", "single", "recent",
                 "previous", "dirty", "track", "cuts", "volume", "atoms")

    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.scan, self.join = items, scan, join
        self.identity, self.width, self.single = identity, width, states == 1
        self.clear()

    def clear(self):
        self.recent = {}
        self.previous = self.track = self.cuts = None
        self.dirty = set()
        self.volume = 0
        self.atoms = {}

    def raw(self, lo, hi, state):
        data = self.data
        piece = data if not lo and hi == len(data) else data[lo:hi]
        return self.scan(tuple(piece), lo, state)

    def extend(self, lo, hi, state, prev):
        start, stop, entry, (q, value) = prev
        if lo < start:
            incoming, left = self.raw(lo, start, state)
            if incoming != entry:
                q, right = self.raw(start, hi, incoming)
                return q, self.join(left, right)
            value = self.join(left, value)
        if stop < hi:
            q, right = self.raw(stop, hi, q)
            value = self.join(value, right)
        return q, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        if hi - lo < 2 * self.width:
            pair = self.raw(lo, hi, state)
        else:
            prev = self.previous
            if prev and lo == prev[0] and hi == prev[1]:
                if not self.dirty and state == prev[2]:
                    pair = prev[3]
                elif self.single:
                    if self.track is None:
                        self.track = _Tree(self, lo, hi)
                    else:
                        tree, self.track = self.track, None
                        tree.repair(self, lo, hi, self.dirty)
                        self.track = tree
                    pair = 0, self.track.levels[-1][0]
                else:
                    if self.track is None:
                        self.track = _Branch(lo, hi)
                    for block in self.dirty:
                        self.track.touch(lo + block * self.width, self.width)
                    pair = self.track.run(self, state)
            else:
                self.track = None
                if (prev and not self.dirty and hi >= prev[1]
                        and (lo < prev[0] or (lo == prev[0] and state == prev[2]))
                        and (self.cuts is None or prev[0] - lo + hi - prev[1] <= self.width)):
                    pair = self.extend(lo, hi, state, prev)
                else:
                    if self.cuts is None and self.volume and (
                        self.volume >= len(self.data) or
                        min(prev[1], hi) - max(prev[0], lo) >= 2 * self.width
                    ):
                        self.cuts = _Cuts()
                    if self.cuts is None:
                        pair = self.raw(lo, hi, state)
                    else:
                        pair = self.cuts.query(self, lo, hi, state)
            self.previous = lo, hi, state, pair
            self.dirty.clear()
            if self.volume < len(self.data):
                self.volume += hi - lo
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) == 128:
                self.atoms.clear()
            self.atoms[index] = atom = _Atom()
        if count == 1:
            pair = atom.edges.get(state)
            if pair is None:
                atom.edges[state] = pair = self.scan((self.data[index],), index, state)
            return pair
        key = count, state
        pair = atom.recent.get(key)
        if pair is None:
            pair = atom.walk(self, index, count, state)
            if len(atom.recent) == 256:
                atom.recent.clear()
            atom.recent[key] = pair
        return pair

    def replace(self, edits):
        data, prev, changed = self.data, self.previous, False
        for i, x in edits:
            if data[i] is x:
                continue
            if not changed:
                if type(data) is tuple:
                    self.data = data = list(data)
                self.recent.clear()
                self.cuts = None
                self.volume = 0
                changed = True
            data[i] = x
            if self.atoms:
                self.atoms.pop(i, None)
            if prev and prev[0] <= i < prev[1]:
                self.dirty.add((i - prev[0]) // self.width)
                if 2 * len(self.dirty) * self.width >= prev[1] - prev[0]:
                    self.previous = self.track = prev = None
                    self.dirty.clear()
