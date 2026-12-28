"""Adaptive factorizations of ordered scans over immutable values."""

from bisect import bisect_right


class _Orbit:
    """Demand-driven prefixes, with period summaries shared across starts."""

    __slots__ = ("path", "seen", "anchor", "last", "reply")

    def __init__(self, state, empty):
        self.path = [(state, empty)]
        self.seen = {state: 0}
        self.anchor = None
        self.last = 0

    def _close(self, start, steps, bridges, view):
        # Fold forward from the cycle entry, then backward towards it.
        # Every phase gets a bridge to the SAME lap boundary.
        path = self.path
        origin = path[start][0]
        if start:
            lap = [(origin, view.empty)]
            for j in range(start, len(path) - 1):
                edge = steps[path[j][0]]
                lap.append(edge if j == start else (edge[0], view.join(lap[-1][1], edge[1])))
        else:
            lap = path
        length = len(lap) - 1
        powers = [lap[-1][1]]
        bridges[origin] = 0, view.empty, lap, powers
        for j in range(length - 1, 0, -1):
            state = lap[j][0]
            value = steps[state][1]
            suffix = value if j == length - 1 else view.join(value, suffix)
            bridges[state] = length - j, suffix, lap, powers
        self.seen = None
        self.anchor = start
        view.space += 2 * length + 1

    def evaluate(self, count, index, steps, bridges, view):
        path = self.path
        join = view.join
        while count >= len(path):
            i = len(path) - 1 if self.anchor is None else self.anchor
            q, acc = path[i]
            link = bridges.get(q)
            if link is not None and i + link[0] <= count:
                distance, suffix, lap, powers = link
                if distance:
                    acc = join(acc, suffix) if i else suffix
                    i += distance
                copies, rest = divmod(count - i, len(lap) - 1)
                while copies:
                    bit = copies & -copies
                    level = bit.bit_length() - 1
                    while len(powers) <= level:
                        powers.append(join(powers[-1], powers[-1]))
                        view.space += 1
                    acc = join(acc, powers[level]) if i else powers[level]
                    i += bit * (len(lap) - 1)
                    copies -= bit
                end, last = lap[rest]
                if rest:
                    acc = join(acc, last) if i else last
                return end, acc

            edge = steps.get(q)
            if edge is None:
                edge = steps[q] = view._raw(index, index + 1, q)
                view.space += 1
            end, value = edge
            path.append(edge if i == 0 else (end, join(acc, value)))
            view.space += 1
            if end not in bridges:
                start = self.seen.get(end)
                if start is None:
                    self.seen[end] = i + 1
                else:
                    self._close(start, steps, bridges, view)
        return path[count]


class _View:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.empty = scan, join, identity
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << max(0, self.blocks - 1).bit_length()
        self.single = states == 1
        self.edit_limit = max(1, self.n.bit_length() ** 2)
        self.power_limit = max(4096, 4 * states)
        self.clear()

    def clear(self):
        self.tree = None
        self.wings = {} if self.single else None
        self.room = max(1024, 4 * self.blocks)
        self.dense = False
        self.recent = {}
        self.pending = self.prior = self.cuts = None
        self.gaps = {}
        self.runs = {}
        self.space = 0

    def _raw(self, a, b, q):
        return self.scan(tuple(self.data[a:b]), a, q)

    def _node(self, i, q):
        """Most recent evaluation per aligned span. Padding has no value."""
        entry = self.tree[i]
        if entry is not None and entry[0] == q:
            return entry[1]
        if i >= self.base:
            a = (i - self.base) * self.width
            if a >= self.n:
                return None
            ans = self._raw(a, a + self.width, q)
        else:
            ans = self._node(2 * i, q)
            if ans is None:
                return None
            right = self._node(2 * i + 1, ans[0])
            if right is not None:
                ans = right[0], self.join(ans[1], right[1])
        self.tree[i] = q, ans
        return ans

    def _crossing(self, lo, hi):
        """Stateless block interval. Extend two folds from its dyadic split."""
        if hi == lo + 1:
            return self._node(self.base + lo, 0)[1]
        bit = (lo ^ (hi - 1)).bit_length() - 1
        mid = ((lo >> bit) | 1) << bit
        pair = self.wings.get(mid)
        if pair is None:
            pair = self.wings[mid] = [], []
        left, right = pair
        a, b = mid - lo, hi - mid
        while len(left) < a:
            item = self._node(self.base + mid - 1 - len(left), 0)[1]
            left.append(self.join(item, left[-1]) if left else item)
            self.room -= 1
        while len(right) < b:
            item = self._node(self.base + mid + len(right), 0)[1]
            right.append(self.join(right[-1], item) if right else item)
            self.room -= 1
        if self.room <= 0:
            self.wings = None
        return self.join(left[a - 1], right[b - 1])

    def _range(self, a, b, q):
        w = self.width
        if b - a <= 2 * w:
            return self._raw(a, b, q)
        if self.tree is None:
            self.tree = [None] * (2 * self.base)
        if a == 0 and b == self.n:
            return self._node(1, q)

        first = (a + w - 1) // w
        stop = self.blocks if b == self.n else b // w
        if self.wings is not None:
            value = self._crossing(first, stop)
            if a < first * w:
                value = self.join(self._raw(a, first * w, 0)[1], value)
            if stop * w < b:
                value = self.join(value, self._raw(stop * w, b, 0)[1])
            return 0, value

        left, right = first + self.base, stop + self.base
        ahead, behind = [], []
        while left < right:
            if left & 1:
                ahead.append(left)
                left += 1
            if right & 1:
                right -= 1
                behind.append(right)
            left >>= 1
            right >>= 1
        ahead.extend(reversed(behind))

        acc = None
        if a < first * w:
            acc = self._raw(a, first * w, q)
        for node in ahead:
            if acc is None:
                acc = self._node(node, q)
            else:
                end, value = self._node(node, acc[0])
                acc = end, self.join(acc[1], value)
        if stop * w < b:
            end, value = self._raw(stop * w, b, acc[0])
            acc = end, self.join(acc[1], value)
        return acc

    def _focus(self, changes):
        """Keep a factorization while every edit lands inside its open windows."""
        cuts = self.cuts
        prior, self.prior = self.prior, changes
        if cuts and all(bisect_right(cuts, p) & 1 for p in changes):
            return
        self.cuts = None
        self.gaps.clear()
        if not prior:
            return
        touched = changes | prior
        # One recurring position is weak evidence if the other edits roam.
        # Require a stable footprint for widely separated windows.
        if changes != prior and max(touched) - min(touched) >= self.width:
            return
        # Merge near edits to limit the number of joins.
        edges = []
        radius = self.width.bit_length()
        for p in sorted(touched):
            if not edges or p - edges[-1] > radius:
                edges.extend((p, p + 1))
            else:
                edges[-1] = p + 1
        if len(edges) == 2 and changes != prior:
            # A shifting cluster gets a little room to move on its next edit.
            pad = min(radius, self.n // 12)
            edges[0] = max(0, edges[0] - pad)
            edges[1] = min(self.n, edges[1] + pad)
        length = sum(edges[1::2]) - sum(edges[::2])
        if 3 * length <= self.n and len(edges) <= 2 * self.n.bit_length():
            self.cuts = edges + [self.n]

    def _whole(self, q):
        changes, self.pending = self.pending, set()
        if changes is None:
            self.cuts = self.prior = None
            self.gaps.clear()
        elif changes:
            self._focus(changes)

        if self.cuts is None:
            if self.dense:
                return self._raw(0, self.n, q)
            return self._range(0, self.n, q)

        start = 0
        for j, stop in enumerate(self.cuts):
            if start == stop:
                continue
            if j & 1:
                end, value = self._raw(start, stop, q)
            else:
                key = j, q
                memo = self.gaps.get(key)
                if memo is None:
                    if len(self.gaps) >= 4 * len(self.cuts):
                        self.gaps.clear()
                    memo = self.gaps[key] = self._range(start, stop, q)
                end, value = memo
            total = self.join(total, value) if start else value
            q, start = end, stop
        return q, total

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.empty
        key = lo, hi, state
        ans = self.recent.get(key)
        if ans is None:
            if not lo and hi == self.n:
                ans = self._whole(state)
            else:
                ans = self._range(lo, hi, state)
            if len(self.recent) >= 128:
                self.recent.clear()
            self.recent[key] = ans
        return ans

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, w = self.data, self.width
        dirty = set()
        pending = self.pending
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            dirty.add(i // w)
            if self.runs:
                self.runs.pop(i, None)
            if pending is not None:
                pending.add(i)
                if len(pending) > self.edit_limit:
                    pending = None
        self.pending = pending
        if not dirty:
            return
        self.recent.clear()
        self.wings = None
        self.dense = 2 * len(dirty) >= self.blocks
        tree = self.tree
        if self.dense:
            self.tree = None
        elif tree is not None:
            for block in dirty:
                node = self.base + block
                while node and tree[node] is not None:
                    tree[node] = None
                    node >>= 1

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.empty
        bucket = self.runs.get(index)
        if bucket is None:
            bucket = self.runs[index] = ({}, {}, {})
        steps, paths, bridges = bucket
        if count == 1:
            result = steps.get(state)
            if result is None:
                result = steps[state] = self._raw(index, index + 1, state)
                self.space += 1
        else:
            orbit = paths.get(state)
            if orbit is None:
                orbit = paths[state] = _Orbit(state, self.empty)
                self.space += 1
            elif count < len(orbit.path):
                return orbit.path[count]
            elif orbit.last == count:
                return orbit.reply
            result = orbit.evaluate(count, index, steps, bridges, self)
            orbit.last, orbit.reply = count, result
        if self.space > self.power_limit:
            self.runs.clear()
            self.space = 0
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)
