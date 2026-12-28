"""Ordered interval reductions using shared boundaries and cycle anchors."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Intervals(items, scan, join, identity, width, states)


class _Intervals:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.empty = identity
        self.width = width
        self.single = states == 1
        self.clear()

    def clear(self):
        self.answers = {}
        self.bridges = {}
        self.focus = self.tree = None
        self.dirty = set()
        self.atoms = {}

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, atoms = self.data, self.atoms
        focus = self.focus
        if not atoms and (focus is None or len(edits) * 4 >= len(data)):
            for pos, value in edits:
                data[pos] = value
            self.clear()
            return
        for pos, value in edits:
            data[pos] = value
            if atoms:
                atoms.pop(pos, None)
            if focus is not None and focus[0] <= pos < focus[1]:
                self.dirty.add(pos // self.width)
        self.answers.clear()
        self.bridges.clear()

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.empty
        key = lo, hi, state
        hit = self.answers.get(key)
        if hit is not None:
            return hit
        if len(self.answers) >= 2048:
            self.answers.clear()
            self.bridges.clear()

        if not self.single or hi - lo < self.width * 2:
            result = self.scan(tuple(self.data[lo:hi]), lo, state)
        elif self.focus == key:
            if self.dirty:
                self._repair(lo, hi)
            result = self.tree[3]
        else:
            if self.focus is None or (lo == 0 and hi == len(self.data)):
                result = self.scan(tuple(self.data[lo:hi]), lo, state)
            else:
                result = self._cross(lo, hi)
            self.focus = key
            self.tree = [lo // self.width, (hi - 1) // self.width + 1, None, result]
            self.dirty.clear()
        self.answers[key] = result
        return result

    def _cross(self, lo, hi):
        # All ranges with the same highest differing endpoint bit and prefix
        # straddle the same cut. Extend the closest contained span on each side.
        bit = (lo ^ (hi - 1)).bit_length() - 1
        cut = (hi - 1) >> bit << bit
        entry = self.bridges.get(cut)
        if entry is None:
            entry = self.bridges[cut] = ([], [], {})
        left, right, values = entry
        data, scan, join = self.data, self.scan, self.join
        if lo not in values:
            p = bisect_left(left, lo)
            end = left[p] if p < len(left) else cut
            # An outer cached span cannot be shortened. Leave an interior
            # checkpoint when advancing inwards across a large gap.
            if p and end - lo > self.width:
                m = (lo + end) // 2
                x = scan(tuple(data[m:end]), m, 0)[1]
                values[m] = x if end == cut else join(x, values[end])
                left.insert(p, m)
                end = m
            x = scan(tuple(data[lo:end]), lo, 0)[1]
            values[lo] = x if end == cut else join(x, values[end])
            left.insert(p, lo)
        if hi not in values:
            p = bisect_left(right, hi)
            start = right[p - 1] if p else cut
            if p < len(right) and hi - start > self.width:
                m = (start + hi) // 2
                y = scan(tuple(data[start:m]), start, 0)[1]
                values[m] = y if start == cut else join(values[start], y)
                right.insert(p, m)
                start = m
                p += 1
            y = scan(tuple(data[start:hi]), start, 0)[1]
            values[hi] = y if start == cut else join(values[start], y)
            right.insert(p, hi)
        return 0, join(values[lo], values[hi])

    def _repair(self, lo, hi):
        # A node holds [first block, block limit, ordered children, reply].
        # Split at an actual edited block. Untouched gaps stay single scans.
        dirty = sorted(self.dirty)
        data, width, scan = self.data, self.width, self.scan
        work = [(self.tree, 0, len(dirty), 0)]
        combine = []
        for node, i, j, depth in work:
            a, b, children, _ = node
            if i == j or (j - i) * 3 >= b - a:
                start, stop = max(lo, a * width), min(hi, b * width)
                node[3] = scan(tuple(data[start:stop]), start, 0)
                node[2] = None
                continue
            if children is None:
                pivot = dirty[(i + j) // 2]
                # Preserve the first hot block. Farther down, halve a gap
                # when a moving edit would otherwise peel off just one edge.
                if depth and 4 * min(pivot - a, b - pivot - 1) < b - a:
                    mid = (a + b) // 2
                    children = [[a, mid, None, None], [mid, b, None, None]]
                else:
                    children = []
                    if a < pivot:
                        children.append([a, pivot, None, None])
                    children.append([pivot, pivot + 1, None, None])
                    if pivot + 1 < b:
                        children.append([pivot + 1, b, None, None])
                node[2] = children
            combine.append(node)
            for child in children:
                end = bisect_left(dirty, child[1], i, j)
                if i != end or child[3] is None:
                    work.append((child, i, end, depth + 1))
                i = end

        join = self.join
        for parent in reversed(combine):
            children = parent[2]
            value = join(children[0][3][1], children[1][3][1])
            if len(children) == 3:
                value = join(value, children[2][3][1])
            parent[3] = 0, value
        self.dirty.clear()

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.empty
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) >= 256:
                self.atoms.clear()
            atom = self.atoms[index] = ({}, {}, {})
        hops, routes, recent = atom
        if count == 1:
            hit = hops.get(state)
            if hit is None:
                hit = hops[state] = self.scan((self.data[index],), index, state)
            return hit
        key = state, count
        hit = recent.get(key)
        if hit is not None:
            return hit
        route = routes.get(state)
        if route is None and count >= 4:
            self._discover(index, count, state, hops, routes)
            route = routes.get(state)
        if route is not None and route[0] <= count:
            hit = self._via_cycle(route, count)
        else:
            # The requested walk ends before a known anchor.
            hit = hops.get(state)
            if hit is None:
                hit = hops[state] = self.scan((self.data[index],), index, state)
            end, value = hit
            join = self.join
            for _ in range(count - 1):
                step = hops.get(end)
                if step is None:
                    step = hops[end] = self.scan((self.data[index],), index, end)
                end, value = step[0], join(value, step[1])
            hit = end, value
        if len(recent) >= 256:
            recent.clear()
        recent[key] = hit
        return hit

    def _discover(self, index, count, start, hops, routes):
        # Each functional graph component shares one cycle orientation.
        path, seen = [], {}
        s = start
        while s not in routes and s not in seen:
            if len(path) == count:
                return
            seen[s] = len(path)
            path.append(s)
            edge = hops.get(s)
            if edge is None:
                edge = hops[s] = self.scan((self.data[index],), index, s)
            s = edge[0]

        join = self.join
        if s not in routes:
            # s is the anchor. Cache all ordered prefixes from it.
            prefix = [(s, self.empty), hops[s]]
            for q in path[seen[s] + 1:]:
                nxt, value = hops[q]
                prefix.append((nxt, join(prefix[-1][1], value)))
            cycle = prefix, [prefix[-1][1]], {}, [0, self.empty]
            routes[s] = 0, self.empty, cycle

        # Every other state now reaches a known route in one hop.
        for q in reversed(path):
            if q == s:
                continue
            nxt, value = hops[q]
            distance, suffix, cycle = routes[nxt]
            routes[q] = distance + 1, join(value, suffix) if distance else value, cycle

    def _via_cycle(self, route, count):
        distance, total, cycle = route
        prefix, powers, digits, window = cycle
        turns, tail = divmod(count - distance, len(prefix) - 1)
        join = self.join
        # Share the last multiple of sixteen tours across nearby counts.
        high = turns & ~15
        have = high != 0 and window[0] == high
        if have:
            product = window[1]
            turns -= high
        # Each shifted hexadecimal digit denotes complete cycles. At most
        # sixteen such factors are needed even for 63-bit counts.
        while turns:
            top = turns.bit_length() - 1
            shift = top & ~3
            block = turns >> shift << shift
            turns -= block
            if block in digits:
                value = digits[block]
            else:
                while len(powers) <= top:
                    powers.append(join(powers[-1], powers[-1]))
                value = powers[top]
                rest = block - (1 << top)
                while rest:
                    bit = rest.bit_length() - 1
                    value = join(value, powers[bit])
                    rest -= 1 << bit
                digits[block] = value
            product = join(product, value) if have else value
            have = True
            if shift and turns < 16:
                window[0], window[1] = high, product
        if have:
            total = join(total, product) if distance else product
        end, suffix = prefix[tail]
        if tail:
            total = join(total, suffix) if distance or have else suffix
        return end, total
