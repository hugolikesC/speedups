"""Demand-driven folds over opaque immutable items and contributions."""


def _close(path, start, atoms, loops, join, unit):
    """Index every rotation by its ordered suffix leading back to the pivot."""
    if start:
        prefix = [(path[start][0], unit)]
        for j in range(start, len(path) - 1):
            end, value = atoms[path[j][0]]
            prefix.append((end, join(prefix[-1][1], value)))
    else:
        prefix = path
    powers, totals = [prefix[-1][1]], {}
    loops[prefix[0][0]] = (0, unit, prefix, powers, totals)
    tail = unit
    for j in range(len(prefix) - 2, 0, -1):
        state = prefix[j][0]
        tail = join(atoms[state][1], tail)
        loops[state] = (len(prefix) - 1 - j, tail, prefix, powers, totals)


def _turns(total, count, route, join, unit):
    distance, arc, prefix, powers, totals = route
    if distance:
        total = arc if total is unit else join(total, arc)
    turns, rest = divmod(count - distance, len(prefix) - 1)
    if turns and powers[0] is not unit:
        # Different starts and counts can share an identical middle section.
        if turns not in totals:
            bit = turns.bit_length() - 1
            while len(powers) <= bit:
                x = powers[-1]
                powers.append(join(x, x))
            value = powers[bit]
            left = turns ^ (1 << bit)
            while left:
                bit = left.bit_length() - 1
                value = join(value, powers[bit])
                left ^= 1 << bit
            if len(totals) == 8:
                totals.clear()
            totals[turns] = value
        total = totals[turns] if total is unit else join(total, totals[turns])
    end, tail = prefix[rest]
    return end, join(total, tail) if rest else total


def _walk(index, count, state, bank, scan, join, unit):
    item, atoms, paths, loops, _ = bank
    saved = paths.get(state)
    if saved is None:
        if len(paths) == 16:
            paths.clear()
        saved = paths[state] = ([(state, unit)], {state: 0})
    path, seen = saved
    while len(path) <= count:
        state, total = path[-1]
        route = loops.get(state)
        remaining = count + 1 - len(path)
        if route is not None and remaining >= route[0]:
            return _turns(total, remaining, route, join, unit)
        pair = atoms.get(state)
        if pair is None:
            pair = atoms[state] = scan(item, index, state)
        nxt, value = pair
        path.append(pair if len(path) == 1 else (nxt, join(total, value)))
        if route is None:
            start = seen.get(nxt)
            if start is None:
                seen[nxt] = len(path) - 1
            else:
                _close(path, start, atoms, loops, join, unit)
                seen.clear()
    return path[count]


class _View:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n = items, len(items)
        self.scan, self.join, self.unit = scan, join, identity
        self.single = states == 1
        self.run_limit = max(1, min(128, 8192 // states))
        self.width = width
        self.grain = max(1, width // 4) if self.single else width
        self.blocks = (self.n + width - 1) // width
        self.clear()

    def clear(self):
        self.root = self.tree = None
        self.dirty = {}
        self.focus = {}
        self.recent = {}
        self.pages = {}
        self.wings = {}
        self.runs = {}

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        bank = self.runs.get(index)
        if bank is None:
            if len(self.runs) == self.run_limit:
                self.runs.clear()
            bank = self.runs[index] = ((self.data[index],), {}, {}, {}, {})
        item, atoms, _, _, cached = bank
        if count == 1:
            pair = atoms.get(state)
            if pair is None:
                pair = atoms[state] = self.scan(item, index, state)
            return pair
        key = state, count
        pair = cached.get(key)
        if pair is None:
            pair = _walk(index, count, state, bank, self.scan, self.join, self.unit)
            if len(cached) == 64:
                cached.clear()
            cached[key] = pair
        return pair

    def _raw(self, lo, hi, state=0):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _repair(self, block, edit):
        # A second nearby batch isolates a moving window inside this leaf.
        lo = block * self.width
        hi = min(lo + self.width, self.n)
        a, b = edit
        saved = self.focus.get(block)
        if saved and len(saved) == 4 and saved[0] <= a and b <= saved[1]:
            a, b, left, right = saved
        else:
            if saved and len(saved) == 2:
                a, b = min(a, saved[0]), max(b, saved[1])
            if not saved or len(saved) != 2 or 4 * (b - a) > hi - lo:
                self.focus[block] = edit
                return self._raw(lo, hi)[1]
            if b - a > 1:
                pad = (hi - lo) // 16
                a, b = max(lo, a - pad), min(hi, b + pad)
            left = self._raw(lo, a)[1] if lo < a else self.unit
            right = self._raw(b, hi)[1] if b < hi else self.unit
            self.focus[block] = a, b, left, right
        center = self._raw(a, b)[1]
        if left is not self.unit:
            center = self.join(left, center)
        return center if right is self.unit else self.join(center, right)

    def _whole(self):
        dirty, blocks = self.dirty, self.blocks
        if not dirty and self.root is not None:
            return self.root
        if blocks > 1 and len(dirty) * 2 > blocks:
            self.tree = None
            self.focus.clear()
            self.root = self._raw(0, self.n)
        elif self.tree is None:
            base = 1 << (blocks - 1).bit_length()
            tree = [self.unit] * (2 * base)
            for i in range(blocks):
                lo = i * self.width
                tree[base + i] = self._raw(lo, lo + self.width)[1]
            for i in range(base - 1, 0, -1):
                a, b = tree[2 * i], tree[2 * i + 1]
                tree[i] = a if b is self.unit else self.join(a, b)
            self.tree = tree
            self.root = (0, tree[1])
        else:
            tree = self.tree
            base = len(tree) // 2
            parents = set()
            for block, span in dirty.items():
                i = base + block
                value = self._repair(block, span)
                if value is not tree[i]:
                    tree[i] = value
                    if i > 1:
                        parents.add(i >> 1)
            while parents:
                higher = set()
                for i in parents:
                    a, b = tree[2 * i], tree[2 * i + 1]
                    value = a if b is self.unit else self.join(a, b)
                    # A surviving object certifies the entire old input to its parent.
                    if value is not tree[i]:
                        tree[i] = value
                        if i > 1:
                            higher.add(i >> 1)
                parents = higher
            if self.root[1] is not tree[1]:
                self.root = (0, tree[1])
        dirty.clear()
        return self.root

    def _wing(self, cache, mid, size, step):
        # cache[d-1] covers the d pages immediately left or right of mid.
        pages, w = self.pages, self.grain
        for j in range(len(cache), size):
            page = mid + j if step > 0 else mid - j - 1
            if page not in pages:
                pages[page] = self._raw(page * w, (page + 1) * w)[1]
            val = pages[page]
            if j:
                val = self.join(cache[-1], val) if step > 0 else self.join(val, cache[-1])
            cache.append(val)
        return cache[size - 1]

    def _range(self, lo, hi):
        w = self.grain
        first, end = (lo + w - 1) // w, hi // w
        if end - first < 2:
            return self._raw(lo, hi)
        level = (first ^ (end - 1)).bit_length() - 1
        mid = ((end - 1) >> level) << level
        pair = self.wings.get(mid)
        if pair is None:
            self.wings[mid] = ([], [])
            return self._raw(lo, hi)
        left, right = pair
        a, b = mid - first, end - mid
        x = left[a - 1] if a <= len(left) else self._wing(left, mid, a, -1)
        y = right[b - 1] if b <= len(right) else self._wing(right, mid, b, 1)
        value = self.join(x, y)
        if lo != first * w:
            value = self.join(self._raw(lo, first * w)[1], value)
        if hi != end * w:
            value = self.join(value, self._raw(end * w, hi)[1])
        return 0, value

    def _chain(self, lo, hi, state):
        # Only a matching incoming state can reuse a page after earlier edits.
        w = self.grain
        total = self.unit
        while lo < hi:
            page = lo // w
            stop = min((page + 1) * w, hi)
            if stop - lo == w:
                bucket = self.pages.get(page)
                if bucket is None:
                    bucket = self.pages[page] = {}
                pair = bucket.get(state)
                if pair is None:
                    pair = self._raw(lo, stop, state)
                    if len(bucket) == 8:
                        bucket.clear()
                    bucket[state] = pair
                state, value = pair
            else:
                state, value = self._raw(lo, stop, state)
            total = value if total is self.unit else self.join(total, value)
            lo = stop
        return state, total

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.unit
        if self.single and lo == 0 and hi == self.n:
            return self._whole()
        key = lo, hi, state
        result = self.recent.get(key)
        if result is None:
            if hi - lo < 2 * self.grain:
                result = self._raw(lo, hi, state)
            elif self.single:
                result = self._range(lo, hi)
            else:
                result = self._chain(lo, hi, state)
            if len(self.recent) == 256:
                self.recent.clear()
            self.recent[key] = result
        return result

    def _forget(self, page):
        del self.pages[page]
        if self.wings:
            step = 1
            while step <= self.n // self.grain:
                mid = (page & -(2 * step)) + step
                pair = self.wings.get(mid)
                if pair is not None:
                    if page < mid:
                        del pair[0][mid - page - 1:]
                    else:
                        del pair[1][page - mid:]
                step *= 2

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        dirty = self.dirty if self.root is not None else None
        other = bool(self.recent or self.pages or self.runs)
        first, last = self.n, -1
        for i, item in edits:
            if data[i] is item:
                continue
            data[i] = item
            if other:
                self.runs.pop(i, None)
                page = i // self.grain
                if page in self.pages:
                    self._forget(page)
                if i < first:
                    first = i
                if i > last:
                    last = i
            if dirty is not None:
                b = i // self.width
                span = dirty.get(b)
                if span is None:
                    dirty[b] = [i, i + 1]
                    if self.blocks > 1 and 2 * len(dirty) > self.blocks:
                        dirty = None  # A rebuild is already inevitable.
                elif i < span[0]:
                    span[0] = i
                elif i >= span[1]:
                    span[1] = i + 1
        if self.recent and last >= 0:
            self.recent = {k: v for k, v in self.recent.items()
                           if k[1] <= first or k[0] > last}


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)
