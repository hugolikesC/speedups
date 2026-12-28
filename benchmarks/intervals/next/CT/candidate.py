"""Ordered interval reduction with movable edit boundaries and finite orbits."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.mutable = False
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width = width
        self.blocks = (len(items) + width - 1) // width
        self.single = states == 1
        self.slots = max(4, 8192 // max(1, self.blocks))
        self.clear()

    def clear(self):
        self.nodes = {}
        self.seams = {}
        self.recent = {}
        self.runs = {}
        self.pending = self.previous = self.band = None
        self.cold = True
        self.cautious = False
        self.since_write = 0

    def _raw(self, lo, hi, state):
        part = self.data[lo:hi]
        return self.scan(tuple(part) if self.mutable else part, lo, state)

    def _tile(self, start, size, state):
        # Spread the state budget over all possible dyadic block spans.
        key = start, size
        slot = self.nodes.get(key)
        if slot is not None:
            if self.single:
                return slot
            old = slot.get(state)
            if old is not None:
                return old
        if size == 1:
            lo = start * self.width
            pair = self._raw(lo, lo + self.width, state)
        else:
            half = size >> 1
            q, a = self._tile(start, half, state)
            q, b = self._tile(start + half, half, q)
            pair = q, self.join(a, b)
        if self.single:
            self.nodes[key] = pair
        elif slot is None:
            self.nodes[key] = {state: pair}
        else:
            if len(slot) == self.slots:
                del slot[next(iter(slot))]
            slot[state] = pair
        return pair

    def _bridge(self, lo, hi):
        # Only for one state. Cache outward extensions from a common seam.
        shift = (lo ^ (hi - 1)).bit_length() - 1
        mid = ((hi - 1) >> shift) << shift
        a, b = mid - lo, hi - mid
        sides = self.seams.get(mid)
        if sides is None:
            sides = self.seams[mid] = [[], [], 0]
        left, right, credit = sides
        if len(left) < a or len(right) < b:
            # A split cover has popcount(a) + popcount(b) tiles. Only
            # expand these lists against observed potential join savings.
            credit += a.bit_count() + b.bit_count() - 2
            growth = max(0, a - len(left)) + max(0, b - len(right))
            if growth > credit:
                sides[2] = credit
                return None
            sides[2] = credit - growth
        join = self.join
        while len(left) < a:
            value = self._tile(mid - len(left) - 1, 1, 0)[1]
            left.append(join(value, left[-1]) if left else value)
        while len(right) < b:
            value = self._tile(mid + len(right), 1, 0)[1]
            right.append(join(right[-1], value) if right else value)
        return 0, join(left[a - 1], right[b - 1])

    def _range(self, lo, hi, state, stable=False):
        width = self.width
        if hi - lo < 2 * width:
            return self._raw(lo, hi, state)
        first = (lo + width - 1) // width
        stop = self.blocks if hi == self.n else hi // width
        pair = None
        if lo < first * width:
            pair = self._raw(lo, first * width, state)
            state = pair[0]
        middle = self._bridge(first, stop) if stable and stop - first > 1 else None
        if middle is not None:
            pair = middle if pair is None else (0, self.join(pair[1], middle[1]))
        else:
            while first < stop:
                size = 1 << ((stop - first).bit_length() - 1)
                if first:
                    size = min(first & -first, size)
                part = self._tile(first, size, state)
                state = part[0]
                pair = part if pair is None else (state, self.join(pair[1], part[1]))
                first += size
        if stop * width < hi:
            q, tail = self._raw(stop * width, hi, pair[0])
            return q, self.join(pair[1], tail)
        return pair

    def _local(self, key, start, stop, left, incoming, right):
        lo, hi, state = key
        if left is None and lo < start:
            left = self._range(lo, start, state)
        q, value = self._raw(start, stop, state if left is None else left[0])
        if left is not None:
            value = self.join(left[1], value)
        if stop < hi:
            if incoming != q:
                incoming = q
                right = self._range(stop, hi, q)
            q, value = right[0], self.join(value, right[1])
        self.band = key, start, stop, left, incoming, right
        return q, value

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.identity
        key = lo, hi, state
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        edit, last = self.pending, self.previous
        self.pending = None
        if edit is not None:
            self.previous = key, edit, False
        if hi - lo >= 2 * self.width and self.since_write < 3:
            self.since_write += 1
        if self.band is not None and self.band[0] == key:
            self.cautious = False
            answer = self._local(*self.band)
        elif self.cold or hi - lo < 2 * self.width:
            self.cold = False
            answer = self._raw(lo, hi, state)
        else:
            answer = None
            if edit is not None and last is not None and last[0] == key:
                # If the last band moved before reuse, ask for a third batch.
                low = min(edit[0], last[1][0])
                high = max(edit[1], last[1][1])
                span = high - low
                if lo <= low and high <= hi and span <= self.width:
                    if self.cautious and not last[2]:
                        self.previous = key, edit, True
                    else:
                        self.cautious = True
                        pad = min(span // 2, (self.width - span) // 2)
                        answer = self._local(key, max(lo, low - pad), min(hi, high + pad),
                                             None, None, None)
            if answer is None:
                # Short bursts interleaved with writes use repairable tiles.
                stable = self.single and self.since_write == 3
                answer = self._range(lo, hi, state, stable)
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        if not self.mutable:
            self.data = list(self.data)
            self.mutable = True
        low, high = self.pending if self.pending is not None else (self.n, 0)
        dirty = set()
        for index, item in edits:
            self.data[index] = item
            self.runs.pop(index, None)
            dirty.add(index // self.width)
            if index < low:
                low = index
            if index >= high:
                high = index + 1
        self.pending = low, high
        self.since_write = 0
        self.recent.clear()
        self.seams.clear()
        if self.band is not None and (low < self.band[1] or high > self.band[2]):
            self.band = None
        if 2 * len(dirty) >= self.blocks:
            self.nodes.clear()
            self.cold = True
        else:
            for start in dirty:
                size = 1
                while self.nodes.pop((start, size), None) is not None:
                    size *= 2
                    start &= -size

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        entry = self.runs.get(index)
        if entry is None:
            entry = self.runs[index] = ({}, {}, {})
        steps, paths, phases = entry
        if count == 1:
            move = steps.get(state)
            if move is None:
                move = steps[state] = self._raw(index, index + 1, state)
            return move

        path = paths.get(state)
        if path is None:
            if len(paths) == 4:
                del paths[next(iter(paths))]
            path = paths[state] = _Path(state, self.identity)
        prefix = path.prefix
        if count < len(prefix):
            return prefix[count]
        if count == path.last:
            return path.answer

        q, total = prefix[-1]
        join = self.join
        while len(prefix) <= count:
            remaining = count - len(prefix) + 1
            phase = phases.get(q)
            if phase is not None and remaining >= phase[1]:
                wheel, distance = phase
                q, extra = wheel.cross(distance, remaining - distance, steps, join)
                path.last = count
                path.answer = q, extra if len(prefix) == 1 else join(total, extra)
                return path.answer

            move = steps.get(q)
            if move is None:
                move = steps[q] = self._raw(index, index + 1, q)
            q, value = move
            total = value if len(prefix) == 1 else join(total, value)
            prefix.append((q, total))
            if q not in phases:
                pos = path.seen.get(q)
                if pos is None:
                    path.seen[q] = len(prefix) - 1
                else:
                    wheel = _Wheel(prefix, pos, steps, join)
                    wheel.register(phases)
                    # Start powering at the first occurrence of this state.
                    path.prefix = prefix = prefix[:pos + 1]
                    q, total = prefix[-1]
                    path.seen = None
        return prefix[count]


class _Path:
    __slots__ = ("prefix", "seen", "last", "answer")

    def __init__(self, state, identity):
        self.prefix = [(state, identity)]
        self.seen = {state: 0}
        self.last = 0


class _Wheel:
    """Share one set of whole-turn powers across all rotations of a cycle."""
    __slots__ = ("front", "back", "powers")

    def __init__(self, prefix, pos, steps, join):
        if pos == 0:
            self.front = prefix
        else:
            # The old prefixes include the approach to the cycle. Rebuild
            # from its first state since the join need not have an inverse.
            state = prefix[pos][0]
            self.front = [(state, prefix[0][1])]
            for _ in range(pos, len(prefix) - 1):
                state, value = steps[state]
                if len(self.front) > 1:
                    value = join(self.front[-1][1], value)
                self.front.append((state, value))
        self.back = []
        self.powers = [self.front[-1][1]]

    def register(self, phases):
        period = len(self.front) - 1
        phases[self.front[0][0]] = self, 0
        for i in range(1, period):
            phases[self.front[i][0]] = self, period - i

    def cross(self, distance, remaining, steps, join):
        # Walk to the common seam, take full turns, then a prefix.
        back = self.back
        while len(back) < distance:
            state = self.front[-2 - len(back)][0]
            value = steps[state][1]
            back.append(join(value, back[-1]) if back else value)
        turns, rem = divmod(remaining, len(self.front) - 1)
        powers = self.powers
        while len(powers) < turns.bit_length():
            powers.append(join(powers[-1], powers[-1]))
        if distance:
            total = back[distance - 1]
        elif turns:
            bit = turns.bit_length() - 1
            total = powers[bit]
            turns ^= 1 << bit
        else:
            return self.front[rem]
        while turns:
            bit = turns.bit_length() - 1
            total = join(total, powers[bit])
            turns ^= 1 << bit
        q, tail = self.front[rem]
        if rem:
            total = join(total, tail)
        return q, total
