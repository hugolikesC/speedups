"""Ordered interval reductions using flat block summaries and shared cycles."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.scan, self.join = items, scan, join
        self.zero, self.w, self.single = identity, width, states == 1
        self.n = len(items)
        self.blocks = (self.n + width - 1) // width
        self.edge_limit = max(4096, 2 * states)
        self.clear()

    def clear(self):
        self.whole = None
        self.levels = []
        self.dirty = set()
        self.dense = False
        self.credit = self.n
        self.directory = {}
        self.recent = {}
        self.atoms = {}
        self.budget = self.edge_limit
        self.repeats = {}

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        changed = set()
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            changed.add(i // self.w)
            if self.atoms:
                self.atoms.pop(i, None)
        if not changed:
            return
        self.recent.clear()
        self.repeats.clear()
        if self.single:
            self.whole = None
            self.directory.clear()
            self.dirty.update(changed)
            self.dense = 2 * len(self.dirty) >= self.blocks
            if self.dense:
                self.levels.clear()
                self.dirty.clear()
                self.credit = self.n
        else:
            for block in changed:
                self.directory.pop(block, None)

    def _sync(self):
        """Update blocks once each, propagating only new contribution objects."""
        data, scan, w, join = self.data, self.scan, self.w, self.join
        if not self.levels:
            self.levels.append([scan(tuple(data[i:i+w]), i, 0)[1]
                                for i in range(0, self.n, w)])
            self.credit = 0
        elif self.dirty:
            # Detach while updating. An interrupted refresh must rebuild.
            levels, self.levels = self.levels, []
            row = levels[0]
            changed = []
            for b in sorted(self.dirty):
                start = b * w
                value = scan(tuple(data[start:start+w]), start, 0)[1]
                if value is not row[b]:
                    row[b] = value
                    changed.append(b)
            # Compact sorted child indices to distinct parents in the same list.
            for upper in levels[1:]:
                if not changed:
                    break
                used, previous = 0, -1
                for b in changed:
                    p = b >> 1
                    if p == previous:
                        continue
                    previous = p
                    i = p * 2
                    value = row[i]
                    if i + 1 < len(row):
                        value = join(value, row[i+1])
                    if value is not upper[p]:
                        upper[p] = value
                        changed[used] = p
                        used += 1
                del changed[used:]
                row = upper
            self.levels = levels
        self.dirty.clear()

    def _all(self):
        if self.dense or self.n <= self.w:
            return self.scan(tuple(self.data), 0, 0)
        self._sync()
        row = self.levels[-1]
        while len(row) > 1:
            upper = list(map(self.join, row[::2], row[1::2]))
            if len(row) & 1:
                upper.append(row[-1])
            self.levels.append(upper)
            row = upper
        return 0, row[0]

    def _range(self, lo, hi):
        """Disjoint suffix and prefix summaries at the highest differing bit."""
        if not self.levels or self.dirty:
            self._sync()
        row, w, join = self.levels[0], self.w, self.join
        first = (lo + w - 1) // w
        stop = len(row) if hi == self.n else hi // w
        last = stop - 1
        if first == last:
            value = row[first]
        else:
            bit = (first ^ last).bit_length() - 1
            mid = (last >> bit) << bit
            sides = self.directory.get(mid)
            if sides is None:
                sides = self.directory[mid] = ([row[mid-1]], [row[mid]])
            left, right = sides
            a, b = mid - first, stop - mid
            while len(left) < a:
                left.append(join(row[mid-1-len(left)], left[-1]))
            while len(right) < b:
                right.append(join(right[-1], row[mid+len(right)]))
            value = join(left[a-1], right[b-1])
        if lo < first * w:
            head = self.scan(tuple(self.data[lo:first*w]), lo, 0)[1]
            value = join(head, value)
        if stop * w < hi:
            tail = self.scan(tuple(self.data[stop*w:hi]), stop*w, 0)[1]
            value = join(value, tail)
        return 0, value

    def _walk(self, lo, hi, state):
        """Stateful blocks can only be looked up after the preceding block."""
        w, data, scan, join = self.w, self.data, self.scan, self.join
        pos = lo
        while pos < hi:
            block = pos // w
            end = min(hi, (block + 1) * w)
            if pos == block*w and (end == pos+w or end == self.n):
                slot = self.directory.get(block)
                if slot is None:
                    slot = self.directory[block] = {}
                pair = slot.get(state)
                if pair is None:
                    pair = scan(tuple(data[pos:end]), pos, state)
                    if len(slot) >= 8:
                        slot.clear()
                    slot[state] = pair
            else:
                pair = scan(tuple(data[pos:end]), pos, state)
            state, value = pair
            total = value if pos == lo else join(total, value)
            pos = end
        return state, total

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.zero
        if self.single and size == self.n:
            if self.whole is None:
                self.whole = self._all()
            return self.whole
        key = (lo, hi, state)
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        if size < 2 * self.w or self.credit > size:
            if size >= 2 * self.w:
                self.credit -= size
            pair = self.scan(tuple(self.data[lo:hi]), lo, state)
        elif self.single:
            pair = self._range(lo, hi)
        else:
            self.credit = 0
            pair = self._walk(lo, hi, state)
        if len(self.recent) >= 512:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def _trace(self, index, atom, state, count):
        """Install a route to a common cycle anchor for each reached state."""
        piece, edges, routes = atom
        path, seen = [], {}
        at = state
        join = self.join
        while at not in routes:
            if at in seen:
                ring = path[seen[at]:]
                prefix = [self.zero, edges[at][1]]
                for s in ring[1:]:
                    prefix.append(join(prefix[-1], edges[s][1]))
                powers = [prefix.pop()]
                routes[at] = (0, self.zero, (ring, prefix, powers, {}))
                break
            if len(path) == count:
                return None
            seen[at] = len(path)
            path.append(at)
            pair = edges.get(at)
            if pair is None:
                pair = edges[at] = self.scan(piece, index, at)
            at = pair[0]

        distance, head, cycle = routes[at]
        for s in reversed(path):
            if s == at:  # Stop at the anchor before processing its incoming tail.
                distance, head = 0, self.zero
                continue
            value = edges[s][1]
            head = join(value, head) if distance else value
            distance += 1
            routes[s] = (distance, head, cycle)
        return routes[state]

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        if count > 1:
            key = index, count, state
            known = self.repeats.get(key)
            if known is not None:
                return known
        if self.budget <= 0:
            self.atoms.clear()
            self.budget = self.edge_limit
        atom = self.atoms.get(index)
        if atom is None:
            atom = self.atoms[index] = ((self.data[index],), {}, {})
        piece, edges, routes = atom
        if count == 1:
            pair = edges.get(state)
            if pair is None:
                pair = edges[state] = self.scan(piece, index, state)
                self.budget -= 1
            return pair
        old_size = len(edges)
        route = routes.get(state)
        if route is None and count > 4:
            route = self._trace(index, atom, state, count)
        if route is not None and count >= route[0]:
            answer = _follow(route, count, self.join)
        else:
            pair = edges.get(state)
            if pair is None:
                pair = edges[state] = self.scan(piece, index, state)
            state, total = pair
            for _ in range(1, count):
                pair = edges.get(state)
                if pair is None:
                    pair = edges[state] = self.scan(piece, index, state)
                state, value = pair
                total = self.join(total, value)
            answer = state, total
        self.budget -= len(edges) - old_size
        if len(self.repeats) >= 1024:
            self.repeats.clear()
        self.repeats[key] = answer
        return answer


def _follow(route, count, join):
    """Compose the path to the anchor, complete cycles and a final prefix."""
    distance, result, (ring, prefix, powers, products) = route
    turns, extra = divmod(count - distance, len(ring))
    if turns:
        if turns in products:
            whole = products[turns]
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
            if len(products) >= 8:
                products.clear()
            products[turns] = whole
        result = join(result, whole) if distance else whole
    if extra:
        result = prefix[extra] if count == extra else join(result, prefix[extra])
    return ring[extra], result
