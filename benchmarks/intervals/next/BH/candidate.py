"""Lazy interval summaries and shared cycle powers for repeated positions."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Cycle:
    __slots__ = ("prefix", "powers", "recent")

    def __init__(self, path, start, identity, join):
        # All entrances use the same anchor. A cycle rotation need not have
        # the same contribution as the original cycle.
        anchor, row = path[start]
        prefix = [(anchor, identity)]
        value = row.jumps[0][1]
        for i in range(start + 1, len(path)):
            state, row = path[i]
            prefix.append((state, value))
            value = join(value, row.jumps[0][1])
        self.prefix = prefix
        self.powers = [value]
        self.recent = {}

    def laps(self, count, join):
        memo = self.recent
        if count in memo:
            return memo[count]
        powers = self.powers
        top = count.bit_length() - 1
        while len(powers) <= top:
            powers.append(join(powers[-1], powers[-1]))
        value = powers[top]
        rest = count - (1 << top)
        if rest:
            while rest:
                bit = rest.bit_length() - 1
                value = join(value, powers[bit])
                rest -= 1 << bit
            if len(memo) == 16:
                memo.clear()
            memo[count] = value
        return value


class _Row:
    __slots__ = ("jumps", "route")

    def __init__(self, step):
        self.jumps = [step]
        self.route = None


class _Point:
    """All visits to this position preserve its absolute index."""
    __slots__ = ("index", "piece", "scan", "join", "identity", "states",
                 "dense", "rows")

    def __init__(self, owner, index):
        self.index = index
        self.piece = (owner.data[index],)
        self.scan, self.join, self.identity = owner.scan, owner.join, owner.identity
        self.states = owner.states
        self.dense = self.states <= 128
        self.rows = [None] * self.states if self.dense else {}

    def _row(self, state):
        row = self.rows[state] if self.dense else self.rows.get(state)
        if row is None:
            row = _Row(self.scan(self.piece, self.index, state))
            self.rows[state] = row
        return row

    def _trace(self, state, row):
        # Stop on a known route or a repeated state within this walk.
        seen, path = {}, []
        while row.route is None and state not in seen:
            seen[state] = len(path)
            path.append((state, row))
            state = row.jumps[0][0]
            row = self._row(state)
        if row.route is None:
            cycle = _Cycle(path, seen[state], self.identity, self.join)
            row.route = (0, self.identity, cycle)
        distance, tail, cycle = row.route
        for _, entry in reversed(path):
            if entry is row:
                # The anchor itself takes zero steps to reach the anchor.
                distance, tail = 0, self.identity
            else:
                left = entry.jumps[0][1]
                tail = self.join(left, tail) if distance else left
                distance += 1
                entry.route = (distance, tail, cycle)

    def _jump(self, row, bit):
        jumps = row.jumps
        while len(jumps) <= bit:
            mid, left = jumps[-1]
            end, right = self._jump(self._row(mid), len(jumps) - 1)
            jumps.append((end, self.join(left, right)))
        return jumps[bit]

    def apply(self, count, state):
        row = self._row(state)
        if count == 1:
            return row.jumps[0]
        if row.route is None and count >= self.states and count >= 8:
            self._trace(state, row)
        if row.route is not None and count >= row.route[0]:
            distance, value, cycle = row.route
            laps, extra = divmod(count - distance, len(cycle.prefix))
            if laps:
                middle = cycle.laps(laps, self.join)
                value = self.join(value, middle) if distance else middle
            end, right = cycle.prefix[extra]
            if extra:
                value = self.join(value, right) if distance or laps else right
            return end, value

        # Before reaching the anchor, only build powers actually demanded.
        bit = count.bit_length() - 1
        state, value = self._jump(row, bit)
        count -= 1 << bit
        while count:
            bit = count.bit_length() - 1
            state, part = self._jump(self._row(state), bit)
            value = self.join(value, part)
            count -= 1 << bit
        return state, value


class _Engine:
    __slots__ = ("data", "n", "states", "scan", "join", "identity", "width",
                 "blocks", "size", "point_limit", "points", "recent", "seen",
                 "tree", "last")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.states = states
        self.scan, self.join, self.identity = scan, join, identity
        # Bound the flat directory even when the caller requests tiny leaves.
        self.width = max(width, (self.n + 8191) // 8192)
        self.blocks = (self.n + self.width - 1) // self.width
        self.size = 1 << max(0, self.blocks - 1).bit_length()
        self.point_limit = max(1, min(128, 4096 // states))
        self.clear()

    def clear(self):
        self.points = {}
        self.recent = {}
        self.last = None
        self.seen = 0
        self.tree = None

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        point = self.points.get(index)
        if point is None:
            if len(self.points) >= self.point_limit:
                del self.points[next(iter(self.points))]
            point = self.points[index] = _Point(self, index)
        return point.apply(count, state)

    def _raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _node(self, node, start, span, state):
        slots = self.tree[node]
        if slots is not None:
            if self.states == 1:
                return slots
            pair = slots[state] if self.states <= 8 else slots.get(state)
            if pair is not None:
                return pair

        if span == 1:
            lo = start * self.width
            pair = self._raw(lo, lo + self.width, state)
        else:
            half = span >> 1
            pair = self._node(node * 2, start, half, state)
            if start + half < self.blocks:
                end, right = self._node(node * 2 + 1, start + half, half, pair[0])
                pair = end, self.join(pair[1], right)
        if self.states == 1:
            self.tree[node] = pair
        else:
            if self.states <= 8:
                if slots is None:
                    slots = self.tree[node] = [None] * self.states
            elif slots is None or len(slots) == 8:
                slots = self.tree[node] = {}
            slots[state] = pair
        return pair

    def _indexed(self, lo, hi, first, stop, state):
        if lo == 0 and hi == self.n:
            return self._node(1, 0, self.size, state)
        width = self.width
        answer = None
        if lo < first * width:
            answer = self._raw(lo, first * width, state)
            state = answer[0]
        while first < stop:
            span = first & -first
            remaining = stop - first
            if not span or span > remaining:
                span = 1 << (remaining.bit_length() - 1)
            node = (self.size + first) // span
            pair = self._node(node, first, span, state)
            state = pair[0]
            answer = pair if answer is None else (state, self.join(answer[1], pair[1]))
            first += span
        if stop * width < hi:
            end, suffix = self._raw(stop * width, hi, state)
            answer = end, self.join(answer[1], suffix)
        return answer

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if length <= 8 and length < self.n:
            return self._raw(lo, hi, state)
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        width = self.width
        # Extend a recent interval by a short fringe before activating a tree.
        # At the left edge the incoming state must also match at the seam.
        prior = self.last
        if prior is not None and lo == prior[0] and state == prior[2] and 0 < hi - prior[1] <= width:
            end, part = self._raw(prior[1], hi, prior[3][0])
            pair = end, self.join(prior[3][1], part)
        elif (self.states == 1 and prior is not None and hi == prior[1]
              and 0 < prior[0] - lo <= width):
            _, part = self._raw(lo, prior[0], state)
            pair = 0, self.join(part, prior[3][1])
        elif length < 2 * width:
            pair = self._raw(lo, hi, state)
        else:
            first = (lo + width - 1) // width
            stop = self.blocks if hi == self.n else hi // width
            if self.tree is None:
                count = stop - first
                mask = ((1 << count) - 1) << first
                common = (self.seen & mask).bit_count()
                if common >= 2 and 3 * common >= count:
                    self.tree = [None] * (2 * self.size)
                    self.seen = 0
                else:
                    self.seen |= mask
            if self.tree is None:
                pair = self._raw(lo, hi, state)
            else:
                pair = self._indexed(lo, hi, first, stop, state)
        if len(self.recent) == 64:
            self.recent.clear()
        self.last = lo, hi, state, pair
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        for pos, value in edits:
            if self.data[pos] is value:
                continue
            self.data[pos] = value
            self.points.pop(pos, None)
            dirty.add(pos // self.width)
        if not dirty:
            return
        self.recent.clear()
        self.last = None
        if 2 * len(dirty) >= self.blocks:
            self.tree = None
            self.seen = 0
        elif self.tree is None:
            for block in dirty:
                self.seen &= ~(1 << block)
        else:
            # A present parent always has a nonempty slot at each real child.
            for block in dirty:
                node = self.size + block
                while node and self.tree[node] is not None:
                    self.tree[node] = None
                    node >>= 1
