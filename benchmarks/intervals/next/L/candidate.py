"""Exact reductions between reusable cuts. Inputs follow the Interval contract."""


class _Cycle:
    """One canonical rotation of a return path, shared by all entry states."""

    def __init__(self, states, steps, join, zero):
        self.states = states
        self.prefix = [zero]
        total = zero
        for s in states:
            value = steps[s, 1][1]
            total = value if total is zero else join(total, value)
            self.prefix.append(total)
        self.parts = {1: total}
        self.high = 1
        self.fixed = total is zero
        self.recent = {}

    def power(self, n, join, zero):
        # The exponent is positive. Only powers of the same word are regrouped.
        parts = self.parts
        if n in parts:
            return parts[n]
        if n in self.recent:
            return self.recent[n]
        high = self.high
        while not self.fixed and high * 2 <= n:
            a = parts[high]
            b = join(a, a)
            if b is a:
                self.fixed = True
                break
            high *= 2
            parts[high] = b
        self.high = high
        if self.fixed and n >= high:
            # All positive powers of this particular word are now certified equal.
            n = high + n % high
            if n in parts:
                return parts[n]

        # Cache distinct nonzero six-bit digits at their absolute bit positions.
        if len(self.recent) >= 63:
            self.recent.clear()
        stem = n & ~63
        if stem in self.recent:
            remaining, total = n - stem, self.recent[stem]
        else:
            remaining, total = n, zero
        while remaining:
            shift = (remaining.bit_length() - 1) // 6 * 6
            digit = (remaining >> shift) << shift
            remaining -= digit
            x = digit
            while x not in parts:
                x &= x - 1
            while x < digit:
                bit = 1 << ((digit - x).bit_length() - 1)
                parts[x + bit] = join(parts[x], parts[bit])
                x += bit
            total = parts[digit] if total is zero else join(total, parts[digit])
            if 0 < remaining < 64:
                self.recent[stem] = total
        self.recent[n] = total
        return total


class _Walk:
    def __init__(self, index, item, scan, join, zero):
        self.index, self.piece = index, (item,)
        self.scan, self.join, self.zero = scan, join, zero
        self.steps, self.routes = {}, {}

    def short(self, state, n):
        """Cache binary jumps for prefixes that may end before any return."""
        key = state, n
        pair = self.steps.get(key)
        if pair is None:
            if n == 1:
                pair = self.scan(self.piece, self.index, state)
            else:
                p = 1 << ((n - 1).bit_length() - 1)
                mid, left = self.short(state, p)
                end, right = self.short(mid, n - p)
                pair = end, self.join(left, right)
            if (n & (n - 1)) == 0:
                self.steps[key] = pair
        return pair

    def long(self, state, n):
        # Discover a new route only when n exceeds the state count.
        routes, join, zero = self.routes, self.join, self.zero
        if state not in routes:
            path, seen = [], {}
            q = state
            while q not in routes and q not in seen:
                seen[q] = len(path)
                path.append(q)
                q = self.short(q, 1)[0]
            if q not in routes:
                cut = seen[q]
                cycle = _Cycle(path[cut:], self.steps, join, zero)
                routes[q] = 0, zero, cycle
                del path[cut]  # The anchor already has a route of length zero.
            for s in reversed(path):
                end, value = self.steps[s, 1]
                length, tail, cycle = routes[end]
                if tail is not zero:
                    value = join(value, tail)
                routes[s] = length + 1, value, cycle

        distance, total, cycle = routes[state]
        turns, r = divmod(n - distance, len(cycle.states))
        if turns:
            weight = cycle.power(turns, join, zero)
            total = weight if total is zero else join(total, weight)
        if r:
            tail = cycle.prefix[r]
            total = tail if total is zero else join(total, tail)
        return cycle.states[r], total


class _Cuts:
    """Growing disjoint suffix and prefix tables for a fixed, stateless array."""

    def __init__(self, data, width, scan, join):
        self.data, self.scan, self.join = data, scan, join
        self.width = max(1, width // 2)
        self.low, self.high = len(data), 0
        self.columns, self.blocks = {}, {}
        self.ends, self.answers = {}, {}

    def side(self, mid, end, row, left):
        w, scan, join = self.width, self.scan, self.join
        count, edge = divmod(abs(end - mid), w)
        # Clear low bits to find a shorter certified product, then extend it.
        if count and count not in row:
            k, missing = count, []
            while k and k not in row:
                missing.append(k)
                k &= k - 1
            for t in reversed(missing):
                if left:
                    lo, hi = mid - t * w, mid - k * w
                else:
                    lo, hi = mid + k * w, mid + t * w
                key = lo, hi
                if key not in self.blocks:
                    self.blocks[key] = scan(self.data[lo:hi], lo, 0)[1]
                v = self.blocks[key]
                if k:
                    v = join(v, row[k]) if left else join(row[k], v)
                row[t] = v
                k = t
        if not edge:
            return row[count]
        start = end if left else end - edge
        v = scan(self.data[start:start + edge], start, 0)[1]
        if count:
            v = join(v, row[count]) if left else join(row[count], v)
        return v

    def query(self, lo, hi):
        key = lo, hi
        pair = self.answers.get(key)
        if pair is not None:
            return pair
        w = self.width
        fresh = hi <= self.low or lo >= self.high
        if lo < self.low:
            self.low = lo
        if hi > self.high:
            self.high = hi
        if fresh or hi - lo <= 2 * w:
            pair = self.scan(self.data[lo:hi], lo, 0)
        else:
            a, b = lo // w, (hi - 1) // w
            bit = (a ^ b).bit_length() - 1
            mid = ((b >> bit) << bit) * w
            columns = self.columns.get(mid)
            if columns is None:
                columns = self.columns[mid] = [{}, {}, None]
            ends = self.ends
            if len(ends) + 2 > 4096:
                ends.clear()
            a, b = (mid, lo), (mid, hi)
            if a not in ends:
                ends[a] = self.side(mid, lo, columns[0], True)
            if b not in ends:
                ends[b] = self.side(mid, hi, columns[1], False)
            left, right, echo = ends[a], ends[b], columns[2]
            if echo and left is echo[0] and right is echo[1]:
                pair = echo[2]
            else:
                pair = 0, self.join(left, right)
                columns[2] = left, right, pair
        if len(self.answers) >= 2048:
            self.answers.clear()
        self.answers[key] = pair
        return pair


class _Engine:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.base, self.data, self.scan = base, items, scan
        self.join, self.zero = join, identity
        self.width, self.states = width, states
        self.blank = object()
        self.clear()

    def clear(self):
        self.walks, self.runs = {}, {}
        self.cuts = self.fallback = None
        self.edited = False
        self.rows, self.dirty = [], set()
        self.answer = self.gap = None
        self.previous = None
        self.low, self.high = len(self.data), 0

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        key = index, count, state
        pair = self.runs.get(key)
        if pair is not None:
            return pair
        walk = self.walks.get(index)
        if walk is None:
            walk = self.walks[index] = _Walk(index, self.data[index], self.scan,
                                            self.join, self.zero)
        if count <= self.states and (state not in walk.routes or walk.routes[state][0] > count):
            pair = walk.short(state, count)
        else:
            pair = walk.long(state, count)
        if len(self.runs) >= 4096:
            self.runs.clear()
        self.runs[key] = pair
        return pair

    def _piece(self, lo, hi):
        return self.scan(tuple(self.data[lo:hi]), lo, 0)[1]

    def _fill(self, level, i):
        size = self.width << level
        value = self._piece(i * size, (i + 1) * size)
        self.rows[level][i] = value
        return value

    def _context(self, lo, hi):
        """Fold the two exteriors of a hole containing every outstanding edit."""
        w, join, zero = self.width, self.join, self.zero
        a, b = lo // w, (hi - 1) // w
        left = right = zero
        if a * w < lo:
            left = self._piece(a * w, lo)
        if hi < min(len(self.data), (b + 1) * w):
            right = self._piece(hi, (b + 1) * w)
        for level, row in enumerate(self.rows):
            if a & 1:
                v = row[a - 1]
                if v is self.blank:
                    v = self._fill(level, a - 1)
                left = v if left is zero else join(v, left)
            if b + 1 < len(row) and (b & 1) == 0:
                v = row[b + 1]
                if v is self.blank:
                    v = self._fill(level, b + 1)
                right = v if right is zero else join(right, v)
            a >>= 1
            b >>= 1
        return lo, hi, left, right, None

    def _repair(self):
        rows, active, w, join = self.rows, self.dirty, self.width, self.join
        if not rows or len(active) == len(rows[0]) > 1:
            # Defer up to three fine levels. A missing sibling can be scanned
            # at its own extent when an update first exposes that edge.
            data, scan = self.data, self.scan
            blocks = (len(data) + w - 1) // w
            self.rows = []
            for _ in range(min(3, (blocks - 1).bit_length() // 2)):
                self.rows.append([self.blank] * blocks)
                blocks = (blocks + 1) // 2
                w *= 2
            row = [scan(tuple(data[i:i + w]), i, 0)[1] for i in range(0, len(data), w)]
            self.rows.append(row)
            while len(row) > 1:
                it = iter(row)
                parents = [join(a, b) for a, b in zip(it, it)]
                if len(row) & 1:
                    parents.append(row[-1])
                self.rows.append(parents)
                row = parents
        elif len(active) == 1:
            i, = active
            v = self._piece(i * w, (i + 1) * w)
            for level, row in enumerate(rows):
                if v is not self.blank and row[i] is v:
                    break
                row[i] = v
                sibling = i ^ 1
                if sibling < len(row):
                    other = row[sibling]
                    if other is self.blank:
                        other = self._fill(level, sibling)
                    v = join(other, v) if i & 1 else join(v, other)
                i >>= 1
        else:
            for level, row in enumerate(rows):
                up = set()
                for i in active:
                    if level:
                        prev, j = rows[level - 1], i * 2
                        if prev[j] is self.blank:
                            self._fill(level - 1, j)
                        if j + 1 < len(prev) and prev[j + 1] is self.blank:
                            self._fill(level - 1, j + 1)
                        new = prev[j] if j + 1 == len(prev) else join(prev[j], prev[j + 1])
                    else:
                        new = self._piece(i * w, (i + 1) * w)
                    if new is self.blank or new is not row[i]:
                        row[i] = new
                        up.add(i >> 1)
                if not up:
                    break
                active = up

    def _whole(self):
        # Two nearby batches can share a prefix and suffix, even across a seam.
        if self.previous and self.gap is None:
            lo = min(self.low, self.previous[0])
            hi = max(self.high, self.previous[1])
            if hi - lo <= self.width:
                if self.previous != (self.low, self.high):
                    w = self.width
                    lo = lo // w * w
                    hi = min(len(self.data), ((hi - 1) // w + 1) * w)
                self.gap = self._context(lo, hi)
        if self.gap:
            lo, hi, left, right, echo = self.gap
            if lo <= self.low and self.high <= hi:
                value = self._piece(lo, hi)
                if left is not self.zero:
                    value = self.join(left, value)
                if echo and value is echo[0]:
                    return echo[1]
                answer = (0, value if right is self.zero else self.join(value, right))
                self.gap = lo, hi, left, right, (value, answer)
                # The tree stays dirty until an edit escapes this hole.
                return answer
        self._repair()
        self.previous = (self.low, self.high) if self.dirty else None
        self.dirty.clear()
        self.gap = None
        self.low, self.high = len(self.data), 0
        return 0, self.rows[-1][0]

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.zero
        if self.states == 1:
            if lo == 0 and hi == len(self.data):
                if self.answer is None:
                    self.answer = self._whole()
                return self.answer
            if not self.edited:
                if self.cuts is None:
                    self.cuts = _Cuts(tuple(self.data), self.width, self.scan, self.join)
                return self.cuts.query(lo, hi)
        if self.fallback is None:
            self.fallback = self.base(tuple(self.data), self.scan, self.join, self.zero,
                                      width=self.width, states=self.states)
        return self.fallback.query(lo, hi, state)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        changed = False
        for i, value in edits:
            if self.data[i] is value:
                continue
            self.data[i] = value
            changed = True
            if self.walks and self.walks.pop(i, None) is not None:
                self.runs.clear()
            if self.rows:
                self.dirty.add(i // self.width)
                if i < self.low:
                    self.low = i
                if i >= self.high:
                    self.high = i + 1
        if changed:
            self.answer = self.cuts = None
            self.edited = True
            if self.fallback is not None:
                self.fallback.replace(edits)


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(base, items, scan, join, identity, width, states)
