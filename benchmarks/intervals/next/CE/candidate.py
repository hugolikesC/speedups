"""Lazy ordered interval summaries with separate caches for aligned and cut spans."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Index:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.width = width
        self.stateless = states == 1
        self.blocks = (len(items) + width - 1) // width
        self.root = 1 << max(0, self.blocks - 1).bit_length()
        self.tile_limit = max(4096, 4 * self.blocks)
        self.cut_limit = max(512, 4 * self.blocks)
        self.power_limit = max(16384, 63 * states)
        self.clear()

    def _reset_ranges(self):
        self.tiles = {}
        self.insertions = 0
        self._forget_windows()
        self.grain = self.root
        self.credit = 0

    def _forget_windows(self):
        self.cuts = {}
        self.exact = {}
        self.last = self.left = self.right = None
        self.low, self.high = self.n, 0

    def clear(self):
        self._reset_ranges()
        self.powers = {}
        self.power_entries = 0
        self.repetitions = {}

    def _read(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _tile(self, a, b, state):
        # Aligned dyadic nodes have distinct doubled midpoints.
        key = a + b
        cell = self.tiles.get(key)
        if cell is not None and cell is not False:
            if self.stateless:
                return cell
            answer = cell.get(state)
            if answer is not None:
                return answer

        # Read a cold tile in one scan. A dirty tile always splits unless
        # already a leaf. The request's grain limits speculative subdivision.
        if (cell is False and b - a > 1) or b - a > self.grain:
            mid = key >> 1
            answer = self._tile(a, mid, state)
            if mid < self.blocks:
                q, tail = self._tile(mid, b, answer[0])
                answer = q, self.join(answer[1], tail)
        else:
            answer = self._read(a * self.width, min(self.n, b * self.width), state)

        if self.stateless:
            self.tiles[key] = answer
        elif cell is None or cell is False:
            self.tiles[key] = {state: answer}
        else:
            cell[state] = answer
        self.insertions += 1
        return answer

    def _span(self, a, b, state):
        length = b - a
        if not ((a | length) & (length - 1)):
            return self._tile(a, b, state)
        key = a, b, state
        answer = self.cuts.get(key)
        if answer is None:
            # The highest differing bit gives a pivot shared by nearby spans.
            shift = (a ^ (b - 1)).bit_length() - 1
            pivot = ((b - 1) >> shift) << shift
            q, left = self._span(a, pivot, state)
            r, right = self._span(pivot, b, q)
            answer = r, self.join(left, right)
            if len(self.cuts) >= self.cut_limit:
                self.cuts.clear()
            self.cuts[key] = answer
        return answer

    def _extend(self, lo, hi, state, old):
        # Extend a hit on either end without removing a contribution.
        if old is not None and old[2] == state and hi >= old[1]:
            a, b, _, answer = old
            if lo == a or (lo < a and self.stateless):
                if lo < a:
                    _, front = self._read(lo, a, state)
                    answer = answer[0], self.join(front, answer[1])
                if b < hi:
                    q, tail = self._read(b, hi, answer[0])
                    answer = q, self.join(answer[1], tail)
                return answer
        return None

    def _window(self, lo, hi, state):
        w = self.width
        a = (lo + w - 1) // w
        b = self.blocks if hi == self.n else hi // w
        begin, end = a * w, min(b * w, hi)
        # Limit speculative work even when a new span dwarfs earlier spans.
        self.grain = max(2, (b - a) >> 6) if self.stateless else self.root
        if lo < begin:
            piece = self._extend(lo, begin, state, self.left)
            if piece is None:
                piece = self._read(lo, begin, state)
            self.left = lo, begin, state, piece
            q, left = piece
            r, middle = self._span(a, b, q)
            answer = r, self.join(left, middle)
        else:
            answer = self._span(a, b, state)
        if end < hi:
            piece = self._extend(end, hi, answer[0], self.right)
            if piece is None:
                piece = self._read(end, hi, answer[0])
            self.right = end, hi, answer[0], piece
            r, right = piece
            answer = r, self.join(answer[1], right)
        return answer

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.identity
        if lo == 0 and hi == self.n:
            self.grain = max(2, self.root >> 7) if self.tiles.get(self.root) is False else self.root
            answer = self._tile(0, self.root, state)
        elif size < 2 * self.width:
            return self._read(lo, hi, state)
        else:
            key = lo, hi, state
            answer = self.exact.get(key)
            if answer is not None:
                return answer
            last = self.last
            if last is not None and size - (last[1] - last[0]) <= 2 * self.width:
                answer = self._extend(lo, hi, state, last)
            if answer is None:
                if self.credit < self.n and (
                    self.credit < size or last is None or
                    2 * (min(hi, last[1]) - max(lo, last[0])) < size
                ):
                    answer = self._read(lo, hi, state)
                else:
                    answer = self._window(lo, hi, state)
            self.credit = min(self.n, self.credit + size)
            if lo < self.low:
                self.low = lo
            if hi > self.high:
                self.high = hi
            self.last = lo, hi, state, answer
            if len(self.exact) == 64:
                self.exact.clear()
            self.exact[key] = answer
        if self.insertions > self.tile_limit:
            self._reset_ranges()
        return answer

    def _power(self, index, levels, bit, state):
        saved = levels[bit].get(state)
        if saved is not None:
            return saved
        if bit:
            q, left = self._power(index, levels, bit - 1, state)
            r, right = self._power(index, levels, bit - 1, q)
            answer = r, self.join(left, right)
        else:
            answer = self.scan((self.data[index],), index, state)
        levels[bit][state] = answer
        self.power_entries += 1
        return answer

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = index, count, state
        answer = self.repetitions.get(key)
        if answer is not None:
            return answer
        levels = self.powers.get(index)
        if levels is None:
            levels = self.powers[index] = []
        bit = count.bit_length() - 1
        while len(levels) <= bit:
            levels.append({})
        answer = self._power(index, levels, bit, state)
        count -= 1 << bit
        while count:
            bit = count.bit_length() - 1
            q, value = self._power(index, levels, bit, answer[0])
            answer = q, self.join(answer[1], value)
            count -= 1 << bit
        if self.power_entries > self.power_limit:
            self.powers.clear()
            self.power_entries = 0
        if len(self.repetitions) == 256:
            self.repetitions.clear()
        self.repetitions[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        dirty = set()
        powers = self.powers
        for i, item in edits:
            if self.data[i] is item:
                continue
            self.data[i] = item
            dirty.add(i // self.width)
            if powers:
                powers.pop(i, None)
        if not dirty:
            return
        self.repetitions.clear()
        if 3 * len(dirty) >= self.blocks:
            self._reset_ranges()
            return
        # Edits wholly outside the window footprint cannot change its cuts.
        if self.last is not None and any(
            self.low // self.width <= b <= (self.high - 1) // self.width for b in dirty
        ):
            self._forget_windows()
        if self.tiles:
            span = 1
            while span <= self.root:
                for block in dirty:
                    key = (2 * block + 1) * span
                    if key in self.tiles:
                        self.tiles[key] = False
                span *= 2
                dirty = {block >> 1 for block in dirty}
