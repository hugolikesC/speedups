"""Editable ordered folds with reusable gaps between recurrent writes."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width)


class _Powers:
    """One row per reached input state, one column per needed power of two."""
    __slots__ = ("piece", "offset", "scan", "join", "rows", "recent")

    def __init__(self, item, offset, scan, join):
        self.piece = (item,)
        self.offset = offset
        self.scan = scan
        self.join = join
        self.rows = {}
        self.recent = {}

    def at(self, state, bit):
        row = self.rows.get(state)
        if row is None:
            row = [self.scan(self.piece, self.offset, state)]
            self.rows[state] = row
        while len(row) <= bit:
            middle, left = row[-1]
            end, right = self.at(middle, len(row) - 1)
            row.append((end, self.join(left, right)))
        return row[bit]

    def run(self, count, state):
        key = count, state
        result = self.recent.get(key)
        if result is not None:
            return result
        bit = count.bit_length() - 1
        result = self.at(state, bit)
        count -= 1 << bit
        while count:
            bit = count.bit_length() - 1
            end, right = self.at(result[0], bit)
            result = end, self.join(result[1], right)
            count -= 1 << bit
        if len(self.recent) >= 64:
            self.recent.clear()
        self.recent[key] = result
        return result


class _Index:
    def __init__(self, items, scan, join, identity, width):
        self.data = items
        self.scan = scan
        self.join = join
        self.identity = identity
        self.n = len(items)
        self.width = width
        self.blocks = (self.n + width - 1) // width
        self.base = 1 << (max(1, self.blocks) - 1).bit_length()
        self.clear()

    def clear(self):
        self.tree = None
        self.budget = self.n
        self.recent = {}
        self.powers = {}
        self.full = None
        self.dirty = set()
        self.previous = None
        self.plan = None

    def _scan(self, lo, hi, state):
        if hi - lo == 1:
            return self.scan((self.data[lo],), lo, state)
        if lo == 0 and hi == self.n:
            return self.scan(tuple(self.data), 0, state)
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _build(self, state):
        # A full first read supplies all the leaf inputs in one forward pass.
        start = self.base
        tree = [None] * (2 * start)
        w = self.width
        for lo in range(0, self.n, w):
            answer = self.scan(tuple(self.data[lo:lo + w]), lo, state)
            tree[start] = state, answer
            state = answer[0]
            start += 1
        join = self.join
        for i in range(self.base - 1, 0, -1):
            left = tree[2 * i]
            right = tree[2 * i + 1]
            if right is None:
                tree[i] = left
            else:
                tree[i] = left[0], (right[1][0], join(left[1][1], right[1][1]))
        self.tree = tree
        return tree[1][1]

    def _node(self, i, lo, span, state):
        # Each nonempty interval holds at most one incoming state. An absent
        # summary for such an interval implies all its ancestors are absent.
        saved = self.tree[i]
        if saved is not None and saved[0] == state:
            return saved[1]
        if i >= self.base:
            result = self._scan(lo, min(lo + span, self.n), state)
        else:
            half = span // 2
            result = self._node(2 * i, lo, half, state)
            if lo + half < self.n:
                end, right = self._node(2 * i + 1, lo + half, half, result[0])
                result = end, self.join(result[1], right)
        self.tree[i] = state, result
        return result

    def _range(self, lo, hi, state):
        w = self.width
        first = (lo + w - 1) // w
        last = self.blocks if hi == self.n else hi // w
        if self.tree is None or first >= last:
            return self._scan(lo, hi, state)
        result = None
        if lo < first * w:
            result = self._scan(lo, first * w, state)
        while first < last:
            # Largest aligned subtree beginning here and fitting the range.
            size = (self.base + first) & -(self.base + first)
            if size > last - first:
                size = 1 << ((last - first).bit_length() - 1)
            index = (self.base + first) // size
            incoming = state if result is None else result[0]
            piece = self._node(index, first * w, size * w, incoming)
            result = piece if result is None else (piece[0], self.join(result[1], piece[1]))
            first += size
        if last * w < hi:
            end, value = self._scan(last * w, hi, result[0])
            result = end, self.join(result[1], value)
        return result

    def _admit(self, changed):
        # Require reuse evidence from two successive nonempty edit sets.
        prev = self.previous
        if not prev or len(changed) * 4 > self.n:
            return
        if changed == prev and (len(changed) == 1 or 2 * len(changed) < self.blocks):
            hot = changed
        else:
            lo = min(min(prev), min(changed))
            hi = max(max(prev), max(changed))
            if hi - lo + 1 > min(self.width, self.n) // 4:
                return
            hot = set(range(lo, hi + 1))
        # Each piece holds its bounds, whether it can change, and a
        # one-entry cache for the incoming state and complete reply.
        pieces = []
        cursor = 0
        for position in sorted(hot):
            if position > cursor:
                pieces.append([cursor, position, False, -1, None])
            if position == cursor and pieces:
                pieces[-1][1] += 1
            else:
                pieces.append([position, position + 1, True, -1, None])
            cursor = position + 1
        if cursor < self.n:
            pieces.append([cursor, self.n, False, -1, None])
        self.plan = hot, pieces

    def _planned(self, state):
        total = self.identity
        for part in self.plan[1]:
            lo, hi, writable, incoming, saved = part
            if writable:
                if hi == lo + 1:
                    pair = self.scan((self.data[lo],), lo, state)
                else:
                    pair = self._scan(lo, hi, state)
            elif incoming == state:
                pair = saved
            else:
                pair = self._range(lo, hi, state)
                part[3] = state
                part[4] = pair
            state = pair[0]
            total = self.join(total, pair[1]) if lo else pair[1]
        return state, total

    def _whole(self, state):
        changed = self.dirty
        if self.plan is not None and not changed.issubset(self.plan[0]):
            self.plan = None
        if self.plan is None and changed:
            self._admit(changed)
        if self.plan is not None:
            result = self._planned(state)
        elif self.n <= self.width or (self.tree is None and 2 * len(changed) >= self.blocks):
            result = self._scan(0, self.n, state)
        elif self.tree is None:
            result = self._build(state)
        else:
            result = self._node(1, 0, self.base * self.width, state)
        if changed:
            self.previous = changed
            self.dirty = set()
        self.full = state, result
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if lo == 0 and hi == self.n:
            full = self.full
            if full is not None and full[0] == state:
                return full[1]
            return self._whole(state)
        length = hi - lo
        if length < self.width:
            return self._scan(lo, hi, state)
        key = lo, hi, state
        result = self.recent.get(key)
        if result is None:
            if self.tree is None:
                self.budget -= length
                if self.budget <= 0:
                    self.tree = [None] * (2 * self.base)
            result = self._range(lo, hi, state)
            if len(self.recent) >= 64:
                self.recent.clear()
            self.recent[key] = result
        return result

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        powers = self.powers
        ladder = powers.get(index)
        if ladder is None:
            if len(powers) >= 16:
                del powers[next(iter(powers))]
            ladder = _Powers(self.data[index], index, self.scan, self.join)
            powers[index] = ladder
        return ladder.run(count, state)

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        tree = self.tree
        retired = 0
        for position, value in edits:
            if data[position] is value:
                continue
            if type(data) is tuple:
                data = self.data = list(data)
            data[position] = value
            self.dirty.add(position)
            self.full = None
            self.powers.pop(position, None)
            if tree is not None:
                i = self.base + position // self.width
                if tree[i] is not None:
                    retired += 1
                    while i and tree[i] is not None:
                        tree[i] = None
                        i //= 2
        if self.dirty:
            self.recent.clear()
        if 2 * retired >= self.blocks:
            self.tree = None
            self.budget = self.n
