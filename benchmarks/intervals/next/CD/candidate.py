"""Online interval evaluation with separate read, repair and orbit lifetimes."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.mutable = False
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.stateless = states == 1
        # Coarsen large static tables to keep the number of references linear.
        grain = (width + 3) // 4
        budget = max(8192, 4 * ((self.n + width - 1) // width))
        blocks = (self.n + grain - 1) // grain
        while blocks * (blocks.bit_length() + 2) > budget:
            grain *= 2
            blocks = (blocks + 1) // 2
        self.grain = grain
        self.edge_limit = max(512, 4 * states)
        self.clear()

    def clear(self):
        self.answers = {}
        self._cool()
        self.focus = None
        self.root = None
        self.dirty = set()
        self.orbits = {}
        self.edges = 0
        self.replies = {}

    def _raw(self, lo, hi, state):
        if self.mutable:
            piece = tuple(self.data) if lo == 0 and hi == self.n else tuple(self.data[lo:hi])
        else:
            piece = self.data[lo:hi]
        return self.scan(piece, lo, state)

    def _cool(self):
        self.low, self.high, self.heat = self.n, 0, 0
        self.rows = self.tiles = None

    def _extend(self, row, edge, distance, left):
        # Remove the lowest set bit of the distance to step inward.
        # The removed segment is an aligned power of two, reusable even
        # at a different split. Build only the visited boundaries.
        size = distance & -distance
        start = edge if left else edge + 1 - size
        key = start, size
        piece = self.tiles.get(key)
        if piece is None:
            g = self.grain
            piece = self.tiles[key] = self._raw(start * g, min(self.n, (start + size) * g), 0)
        if size < distance:
            parent = edge + size if left else edge - size
            inside = row.get(parent)
            if inside is None:
                inside = self._extend(row, parent, distance - size, left)
            a, b = (piece, inside) if left else (inside, piece)
            piece = 0, self.join(a[1], b[1])
        row[edge] = piece
        return piece

    def _read(self, lo, hi):
        g = self.grain
        if self.rows is None:
            # Disjoint scans cannot pay for a read index. Overlap can.
            self.heat += hi - lo - 2 * g
            self.low = min(self.low, lo)
            self.high = max(self.high, hi)
            if self.heat < self.high - self.low:
                return self._raw(lo, hi, 0)
            self.rows, self.tiles = {}, {}

        left = (lo + g - 1) // g
        right = (hi - 1) // g if hi == self.n else hi // g - 1
        if left == right:
            return self._raw(lo, hi, 0)
        level = (left ^ right).bit_length() - 1
        row = self.rows.get(level)
        if row is None:
            row = self.rows[level] = {}
        a, b = row.get(left), row.get(right)
        if a is None or b is None:
            mid = (right >> level) << level
            if a is None:
                a = self._extend(row, left, mid - left, True)
            if b is None:
                b = self._extend(row, right, right + 1 - mid, False)
        value = self.join(a[1], b[1])
        if lo < left * g:
            value = self.join(self._raw(lo, left * g, 0)[1], value)
        stop = (right + 1) * g
        if stop < hi:
            value = self.join(value, self._raw(stop, hi, 0)[1])
        return 0, value

    def _repair(self, node, lo, hi, state, changes, begin, end):
        # A node stores one entering state, its complete reply and optional
        # children. Split a cold span only on a path to a changed block.
        if begin == end and node is not None and node[0] == state:
            return node
        if hi - lo <= self.width or (begin == end and (node is None or node[2] is None)):
            return state, self._raw(lo, hi, state), None, None
        mid = lo + ((hi - lo - 1) // (2 * self.width) + 1) * self.width
        split = bisect_left(changes, mid, begin, end)
        a = self._repair(node[2] if node else None, lo, mid, state, changes, begin, split)
        b = self._repair(node[3] if node else None, mid, hi, a[1][0], changes, split, end)
        reply = b[1][0], self.join(a[1][1], b[1][1])
        return state, reply, a, b

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.identity
        key = lo, hi, state
        hit = self.answers.get(key)
        if hit is not None:
            return hit

        if key == self.focus:
            if self.dirty:
                changed = sorted(self.dirty)
                self.root = self._repair(self.root, lo, hi, state, changed, 0, len(changed))
                self.dirty.clear()
            answer = self.root[1]
        else:
            if self.stateless and size > 2 * self.grain:
                answer = self._read(lo, hi)
            else:
                answer = self._raw(lo, hi, state)
            if size >= 2 * self.width:
                self.focus = key
                self.root = state, answer, None, None
                self.dirty.clear()

        if len(self.answers) == 512:
            self.answers.clear()
        self.answers[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if not self.mutable:
            self.data = list(self.data)
            self.mutable = True
        changed = False
        focus = self.focus
        for pos, item in edits:
            if self.data[pos] is item:
                continue
            self.data[pos] = item
            changed = True
            if self.orbits:
                retired = self.orbits.pop(pos, None)
                if retired is not None:
                    self.edges -= len(retired.steps)
            if focus is not None and focus[0] <= pos < focus[1]:
                start = focus[0]
                self.dirty.add(start + ((pos - start) // self.width) * self.width)
                if 4 * len(self.dirty) * self.width > focus[1] - start:
                    focus = self.focus = self.root = None
                    self.dirty.clear()
        if changed:
            self._cool()
            self.answers.clear()
            self.replies.clear()

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = index, count, state
        found = self.replies.get(key)
        if found is not None:
            return found
        if count == 1:
            # A single visit needs no orbit, even in a long stream of new items.
            result = self.scan((self.data[index],), index, state)
        else:
            if self.edges > self.edge_limit:
                self.orbits.clear()
                self.edges = 0
            walk = self.orbits.get(index)
            if walk is None:
                walk = self.orbits[index] = _Orbit(index, self.data[index])
            previous = len(walk.steps)
            result = walk.run(count, state, self.scan, self.join, self.identity)
            self.edges += len(walk.steps) - previous
        if len(self.replies) == 1024:
            self.replies.clear()
        self.replies[key] = result
        return result


class _Orbit:
    """A discovered cycle shares one ordered powers list across its phases."""

    def __init__(self, index, item):
        self.offset = index
        self.atom = (item,)
        self.steps = {}
        self.routes = {}
        self.partial = None
        self.lifts = None

    def _part(self, state, count, join):
        # Only reached when two phases compete for the prefix cache.
        # All steps here are already known. Retain power-of-two spans only.
        if count == 1:
            return self.steps[state]
        key = state, count
        hit = self.lifts.get(key)
        if hit is not None:
            return hit
        size = 1 << ((count - 1).bit_length() - 1)
        mid, left = self._part(state, size, join)
        end, right = self._part(mid, count - size, join)
        result = end, join(left, right)
        if size * 2 == count:
            self.lifts[key] = result
        return result

    def _short(self, initial, count, join, identity):
        # Keep just one growing prefix per atom for requests stopping before
        # recurrence. Its length cannot exceed the number of reached states.
        path = self.partial
        if path is not None and path[0][0] != initial and initial in self.routes:
            if self.lifts is None:
                self.lifts = {}
            return self._part(initial, count, join)
        if path is None or path[0][0] != initial:
            path = self.partial = [(initial, identity), self.steps[initial]]
        state, total = path[-1]
        while len(path) <= count:
            state, value = self.steps[state]
            total = join(total, value)
            path.append((state, total))
        return path[count]

    def _cycle(self, vertices, join, identity):
        anchor = vertices[0]
        prefix = [(anchor, identity)]
        total = identity
        for v in vertices:
            state, value = self.steps[v]
            total = join(total, value)
            prefix.append((state, total))
        return 0, identity, prefix, [total]

    def run(self, count, initial, scan, join, identity):
        if self.partial and self.partial[0][0] == initial and count < len(self.partial):
            return self.partial[count]
        if count <= 4:
            step = self.steps.get(initial)
            if step is None:
                step = self.steps[initial] = scan(self.atom, self.offset, initial)
            state, total = step
            for _ in range(1, count):
                step = self.steps.get(state)
                if step is None:
                    step = self.steps[state] = scan(self.atom, self.offset, state)
                total = join(total, step[1])
                state = step[0]
            return state, total
        state = initial
        route = self.routes.get(state)
        if route is not None and count < route[0]:
            return self._short(initial, count, join, identity)
        if route is None:
            seen = {}
            trail = []
            while len(trail) < count:
                route = self.routes.get(state)
                if route is not None and count - len(trail) >= route[0]:
                    break
                if state in seen:
                    route = self._cycle(trail[seen[state]:], join, identity)
                    break
                seen[state] = len(trail)
                trail.append(state)
                step = self.steps.get(state)
                if step is None:
                    step = self.steps[state] = scan(self.atom, self.offset, state)
                state = step[0]
            else:
                return self._short(initial, count, join, identity)

            # Link every new entry to the same cycle anchor. The anchor
            # itself has distance zero, even when revisited after a lap.
            distance, suffix, prefix, powers = route
            for v in reversed(trail):
                if v == state:
                    distance, suffix = 0, identity
                else:
                    distance += 1
                    suffix = join(self.steps[v][1], suffix)
                self.routes[v] = distance, suffix, prefix, powers
            route = self.routes[initial]

        distance, total, prefix, powers = route
        laps, rest = divmod(count - distance, len(prefix) - 1)
        while len(powers) < laps.bit_length():
            powers.append(join(powers[-1], powers[-1]))
        while laps:
            bit = laps.bit_length() - 1
            total = join(total, powers[bit])
            laps -= 1 << bit
        state, part = prefix[rest]
        if rest:
            total = join(total, part)
        return state, total
