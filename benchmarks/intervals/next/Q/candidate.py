"""Editable interval products with certified suffixes on overlapping reads."""

_SHIFT = 10
_PAGE = 1 << _SHIFT


class _Products:
    """Nonempty ordered products of adjacent contributions on one path."""

    __slots__ = ("join", "pages", "top", "values", "marks", "cuts")

    def __init__(self, values, join):
        self.join = join
        n = len(values)
        if n > _PAGE:
            self.pages = pages = []
            totals = []
            for a in range(0, n, _PAGE):
                part = values[a:a + _PAGE]
                page = _Products(part, join)
                pages.append(page)
                totals.append(page.get(0, len(part)))
            self.top = _Products(totals, join)
            return

        self.pages = None
        self.values = values
        self.marks = marks = []
        active = 0
        for i, right in enumerate(values):
            # Each set bit j ends a group of starts whose suffix product
            # is exactly values[j]. Check the shortest suffixes first.
            while active:
                j = active.bit_length() - 1
                left = values[j]
                result = join(left, right)
                if result is left:
                    # Every longer suffix also absorbs this extension.
                    break
                if result is not right:
                    # No certificate. Use disjoint products for this page.
                    self.marks = None
                    self.cuts = [None] * (n - 1).bit_length()
                    return
                active ^= 1 << j
            active |= 1 << i
            marks.append(active)

    def get(self, lo, hi):
        last = hi - 1
        pages = self.pages
        if pages is not None:
            a, b = lo >> _SHIFT, last >> _SHIFT
            if a == b:
                return pages[a].get(lo % _PAGE, last % _PAGE + 1)
            result = pages[a].get(lo % _PAGE, _PAGE)
            if a + 1 < b:
                result = self.join(result, self.top.get(a + 1, b))
            return self.join(result, pages[b].get(0, last % _PAGE + 1))

        values = self.values
        if lo == last:
            return values[lo]
        marks = self.marks
        if marks is not None:
            candidates = marks[last] >> lo
            return values[lo + (candidates & -candidates).bit_length() - 1]

        # The highest differing endpoint bit chooses a unique separating
        # cut. Materialize its level only when a request first needs it.
        level = (lo ^ last).bit_length() - 1
        row = self.cuts[level]
        if row is None:
            row = values.copy()
            half = 1 << level
            join = self.join
            for mid in range(half, len(row), 2 * half):
                for i in range(mid - 2, mid - half - 1, -1):
                    row[i] = join(values[i], row[i + 1])
                for i in range(mid + 1, min(len(row), mid + half)):
                    row[i] = join(row[i - 1], values[i])
            self.cuts[level] = row
        return self.join(row[lo], row[last])


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.n = len(items)
        self.width = width
        self.step = max(1, width // 8)
        self.states = states
        self.blocks = (len(items) + width - 1) // width
        self.capacity = 1 << max(0, self.blocks - 1).bit_length()
        self.clear()

    def clear(self):
        self.recent = {}
        self.edges = {}
        self.anchor = None
        self.powers = {}
        self.runs = {}
        self.tree = None
        self.dirty = set()
        self.view = None
        self.left, self.right, self.volume = self.n, 0, 0

    def _read(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _build(self, a, b, state, first, stop):
        step = self.step
        path = [state] if self.states > 1 else None
        # Nearby stateless reads often move only at the ends. Keep the
        # common core as one atom until a cut actually falls inside it.
        x = y = 0
        if path is None and self.anchor is not None:
            lo, hi, _, _ = self.anchor
            left = max(first, (lo + step - 1) // step)
            right = min(stop, hi // step)
            shared = right - left
            if shared >= 8 and 4 * shared >= 3 * (b - a):
                x, y = left + shared // 8, right - shared // 8
        values = []
        block = a
        while block < b:
            after = y if y and block == x else block + 1
            state, value = self._read(block * step, after * step, state)
            values.append(value)
            block = after
            if path is not None:
                path.append(state)
        self.view = a, b, path, _Products(values, self.join), x, y
        self.left, self.right, self.volume = self.n, 0, 0

    def _edge(self, lo, hi, key, other):
        # In a stateless read a cut determines its whole partial block.
        # Opposite signs distinguish a left cut from a right cut.
        hit = self.edges.get(key)
        if hit is None:
            side = self._read(lo, hi, 0)[1]
            if len(self.edges) >= 512:
                self.edges.clear()
        else:
            side, previous, result = hit
            if previous is other:
                return result
        result = self.join(side, other) if key >= 0 else self.join(other, side)
        self.edges[key] = side, other, result
        return result

    def _range(self, lo, hi, state):
        step = self.step
        first, stop = (lo + step - 1) // step, hi // step
        view = self.view
        if (view is None or first < view[0] or stop > view[1]
                or view[4] < first < view[5] or view[4] < stop < view[5]):
            # Charge admission to actual missed spans. Keep a margin for
            # nearby endpoints, without indexing a distant unused tail.
            self.left = a = min(self.left, first)
            self.right = b = max(self.right, stop)
            self.volume += stop - first
            span = b - a
            if 2 * self.volume < 3 * span:
                return self._read(lo, hi, state)
            limit = self.n // step
            pad = limit if 3 * span >= limit else (span + 1) // 2
            self._build(max(0, a - pad), min(limit, b + pad), state, first, stop)
            view = self.view

        origin, _, path, table, x, y = view
        i, j = first - origin, stop - origin
        start, end = first * step, stop * step
        if path is None:
            if y and stop >= y:
                j -= y - x - 1
                if first >= y:
                    i -= y - x - 1
            value = table.get(i, j)
            if lo < start:
                value = self._edge(lo, start, lo, value)
            if end < hi:
                value = self._edge(end, hi, ~hi, value)
            return 0, value

        head = None
        if lo < start:
            head = self._read(lo, start, state)
            state = head[0]
        if state != path[i]:
            # Try to converge on the recorded path after one whole block.
            part = self._read(start, start + step, state)
            state = part[0]
            head = part if head is None else (state, self.join(head[1], part[1]))
            i += 1
            start += step
            if i == j or state != path[i]:
                if start == hi:
                    return head
                state, tail = self._read(start, hi, state)
                return state, self.join(head[1], tail)

        value = table.get(i, j)
        state = path[j]
        if head is not None:
            value = self.join(head[1], value)
        if end < hi:
            state, tail = self._read(end, hi, state)
            value = self.join(value, tail)
        return state, value

    def _whole(self):
        # A stateless full-range reduction under edits needs only one
        # product at each internal node. Stop at a surviving opaque result.
        tree, p, w = self.tree, self.capacity, self.width
        if tree is None:
            tree = [None] * (2 * p)
            for i in range(self.blocks):
                tree[p + i] = self._read(i * w, (i + 1) * w, 0)
            for i in range(p - 1, 0, -1):
                a, b = tree[2 * i], tree[2 * i + 1]
                tree[i] = a if b is None else (0, self.join(a[1], b[1]))
            self.tree = tree
        elif self.dirty:
            # A failed callback must not leave a partially refreshed root.
            self.tree = None
            parents = set()
            for block in self.dirty:
                leaf = p + block
                fresh = self._read(block * w, (block + 1) * w, 0)
                if fresh[1] is not tree[leaf][1]:
                    tree[leaf] = fresh
                    parents.add(leaf >> 1)
            while parents:
                higher = set()
                for i in parents:
                    a, b = tree[2 * i], tree[2 * i + 1]
                    fresh = a if b is None else (0, self.join(a[1], b[1]))
                    if fresh[1] is not tree[i][1]:
                        tree[i] = fresh
                        if i > 1:
                            higher.add(i >> 1)
                parents = higher
            self.tree = tree
        self.dirty.clear()
        return tree[1]

    def _cold(self, lo, hi, state):
        # An expanding range needs no index if its old incoming state
        # agrees at the splice. Scan only the additional pieces.
        if self.anchor is not None:
            a, b, old_state, answer = self.anchor
            if lo <= a and b <= hi:
                left = self._read(lo, a, state) if lo < a else None
                if (left[0] if left is not None else state) == old_state:
                    end, value = answer
                    if left is not None:
                        value = self.join(left[1], value)
                    if b < hi:
                        end, right = self._read(b, hi, end)
                        value = self.join(value, right)
                    self.anchor = lo, hi, state, (end, value)
                    return end, value
        result = self._range(lo, hi, state)
        self.anchor = (lo, hi, state, result) if self.view is None else None
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if lo == 0 and hi == self.n and self.states == 1 and self.blocks > 1:
            return self._whole()
        key = lo, hi, state
        result = self.recent.get(key)
        if result is None:
            if hi - lo < 2 * self.step:
                result = self._read(lo, hi, state)
            elif self.view is None:
                result = self._cold(lo, hi, state)
            else:
                result = self._range(lo, hi, state)
            if len(self.recent) >= 256:
                self.recent.clear()
            self.recent[key] = result
        return result

    def _grow(self, rows, index, state, level):
        row = rows.get(state)
        if row is None:
            row = rows[state] = [self.scan((self.data[index],), index, state)]
        while len(row) <= level:
            lower = len(row) - 1
            mid, left = row[lower]
            other = rows.get(mid)
            if other is None or len(other) <= lower:
                other = self._grow(rows, index, mid, lower)
            end, right = other[lower]
            row.append((end, self.join(left, right)))
        return row

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        key = index, count, state
        result = self.runs.get(key)
        if result is not None:
            return result
        rows = self.powers.get(index)
        if rows is None:
            if len(self.powers) >= max(4, 1024 // self.states):
                self.powers.clear()
            rows = self.powers[index] = {}
        level = count.bit_length() - 1
        row = rows.get(state)
        if row is None or len(row) <= level:
            row = self._grow(rows, index, state, level)
        result = row[level]
        count -= 1 << level
        while count:
            level = count.bit_length() - 1
            row = rows.get(result[0])
            if row is None or len(row) <= level:
                row = self._grow(rows, index, result[0], level)
            end, right = row[level]
            result = end, self.join(result[1], right)
            count -= 1 << level
        if len(self.runs) >= 256:
            self.runs.clear()
        self.runs[key] = result
        return result

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        changed = False
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            self.data[pos] = value
            changed = True
            self.powers.pop(pos, None)
            if self.tree is not None:
                self.dirty.add(pos // self.width)
            if self.view is not None and self.view[0] <= pos // self.step < self.view[1]:
                self.view = None
        if changed:
            self.recent.clear()
            self.edges.clear()
            self.anchor = None
            self.runs.clear()
            self.left, self.right, self.volume = self.n, 0, 0
            if 2 * len(self.dirty) >= self.blocks:
                self.tree = None
                self.dirty.clear()


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Create a fresh instance for trusted inputs to the interval API."""
    return _Engine(items, scan, join, identity, width, states)
