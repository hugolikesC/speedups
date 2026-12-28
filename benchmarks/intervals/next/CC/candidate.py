"""Online interval evaluation for trusted inputs with opaque contributions."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _View(items, scan, join, identity, width, states)


class _View:
    __slots__ = ("data", "n", "scan", "join", "identity", "single", "width",
                 "tile", "limit", "recent", "cuts", "room", "whole", "levels",
                 "dirty", "powers", "entries", "runs", "long_run", "__weakref__")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan = scan
        self.join = join
        self.identity = identity
        self.single = states == 1
        self.width = width
        self.tile = max(1, width // 4)
        self.limit = max(8192, 63 * states)
        self.long_run = max(16, states)
        self.clear()

    def clear(self):
        self.recent = {}
        self.cuts = {}
        self.room = max(4096, self.n // self.tile)
        self.whole = self.levels = self.dirty = None
        self.powers = {}
        self.entries = 0
        self.runs = {}

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.identity
        if lo == 0 and hi == self.n and self.single:
            if self.whole is None:
                self.whole = self._full()
            return self.whole
        # Avoid building even a lookup key for tiny fragments.
        if size <= 8:
            return self.scan(tuple(self.data[lo:hi]), lo, state)

        key = lo, hi, state
        answer = self.recent.get(key)
        if answer is not None:
            return answer
        if self.single and size >= 4 * self.tile:
            answer = self._crossing(lo, hi)
        else:
            answer = self.scan(tuple(self.data[lo:hi]), lo, state)
        if len(self.recent) == 256:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def _crossing(self, lo, hi):
        # The highest differing bit of the outer complete tiles picks one
        # boundary. Materialize suffixes on its left and prefixes on its right.
        step = self.tile
        a = (lo + step - 1) // step
        b = hi // step
        bit = (a ^ (b - 1)).bit_length() - 1
        mid = ((b - 1) >> bit) << bit
        span = b - a
        data, scan = self.data, self.scan
        slot = self.cuts.get(mid)
        if slot is None:
            self.cuts[mid] = [span, [], []]
            return scan(tuple(data[lo:hi]), lo, 0)
        credit, left, right = slot
        nl, nr = mid - a, b - mid
        join = self.join
        if nl > len(left) or nr > len(right):
            cost = max(0, nl - len(left)) + max(0, nr - len(right))
            if cost > self.room or credit < 2 * cost:
                slot[0] = min(2 * self.room, credit + span)
                return scan(tuple(data[lo:hi]), lo, 0)
            slot[0] -= 2 * cost
            self.room -= cost
            for i in range(len(left), nl):
                offset = (mid - 1 - i) * step
                part = scan(tuple(data[offset:offset + step]), offset, 0)[1]
                left.append(join(part, left[-1]) if i else part)
            for i in range(len(right), nr):
                offset = (mid + i) * step
                part = scan(tuple(data[offset:offset + step]), offset, 0)[1]
                right.append(join(right[-1], part) if i else part)

        total = join(left[nl - 1], right[nr - 1])
        start, stop = a * step, b * step
        if lo < start:
            total = join(scan(tuple(data[lo:start]), lo, 0)[1], total)
        if stop < hi:
            total = join(total, scan(tuple(data[stop:hi]), stop, 0)[1])
        return 0, total

    def _full(self):
        # Build the editable reduction only after a sparse change between
        # whole-range requests. Dense changes start a new cold period.
        data, scan, join, w = self.data, self.scan, self.join, self.width
        dirty = self.dirty
        self.dirty = set()
        if not dirty or 2 * len(dirty) >= (self.n + w - 1) // w:
            self.levels = None
            return scan(tuple(data), 0, 0)

        levels = self.levels
        if levels is None:
            row = [scan(tuple(data[i:i + w]), i, 0)[1] for i in range(0, self.n, w)]
            levels = [row]
            while len(row) > 1:
                next_row = list(map(join, row[::2], row[1::2]))
                if len(row) & 1:
                    next_row.append(row[-1])
                levels.append(next_row)
                row = next_row
            self.levels = levels
        else:
            row = levels[0]
            for i in dirty:
                offset = i * w
                row[i] = scan(tuple(data[offset:offset + w]), offset, 0)[1]
            for parents in levels[1:]:
                dirty = {i >> 1 for i in dirty}
                for i in dirty:
                    j = 2 * i
                    parents[i] = join(row[j], row[j + 1]) if j + 1 < len(row) else row[j]
                row = parents
        return 0, row[0]

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            self.data = data = list(data)
        changed = False
        tiles = set() if self.cuts else None
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            changed = True
            if self.dirty is not None:
                self.dirty.add(i // self.width)
            if tiles is not None:
                tiles.add(i // self.tile)
            if self.powers:
                removed = self.powers.pop(i, None)
                if removed is not None:
                    self.entries -= len(removed[0]) + len(removed[1]) + removed[2]
        if changed:
            self.whole = None
            self.recent.clear()
            self.runs.clear()
            if tiles:
                self._invalidate(tiles)

    def _invalidate(self, tiles):
        blocks = self.n // self.tile
        budget = max(4096, blocks)
        if self.room == budget or len(tiles) * blocks.bit_length() >= blocks:
            self.cuts.clear()
            self.room = budget
            return
        # Every midpoint belongs to exactly one dyadic scale. At that
        # scale only the suffix or prefix reaching this tile can be stale.
        for i in tiles:
            half = 1
            while half < blocks:
                mid = (i & -(2 * half)) + half
                slot = self.cuts.get(mid)
                if slot is not None:
                    if i < mid:
                        arm, keep = slot[1], mid - 1 - i
                    else:
                        arm, keep = slot[2], i - mid
                    if keep < len(arm):
                        self.room += len(arm) - keep
                        del arm[keep:]
                half *= 2

    def _double(self, index, memo, level, state):
        # Each index owns a separate map. Six bits hold all legal exponents.
        key = (state << 6) | level
        pair = memo.get(key)
        if pair is not None:
            return pair
        if not level:
            pair = self.scan((self.data[index],), index, state)
        else:
            left = self._double(index, memo, level - 1, state)
            right = (left if left[0] == state else
                     self._double(index, memo, level - 1, left[0]))
            pair = right[0], self.join(left[1], right[1])
        memo[key] = pair
        return pair

    def _short(self, index, memo, count, state):
        # Consume successively larger set bits, passing on the actual state.
        chunk = count & -count
        answer = self._double(index, memo, chunk.bit_length() - 1, state)
        count -= chunk
        while count:
            chunk = count & -count
            end, part = self._double(index, memo, chunk.bit_length() - 1, answer[0])
            answer = end, self.join(answer[1], part)
            count -= chunk
        return answer

    def _long(self, index, bucket, count, state):
        # After at least S transitions there is room to reach a chosen
        # cycle anchor from any state, including a different cycle phase.
        memo, paths, _ = bucket
        join = self.join
        if state not in paths:
            pos, trail = {}, []
            v = state
            while v not in paths and v not in pos:
                pos[v] = len(trail)
                u, edge = self._double(index, memo, 0, v)
                trail.append((v, edge))
                v = u
            if v not in paths:
                # Prefix r stores the state and contribution after r steps
                # from v. All rotations share powers of this one full lap.
                prefix, value = [], self.identity
                for u, edge in trail[pos[v]:]:
                    prefix.append((u, value))
                    value = join(value, edge)
                powers = [value]
                bucket[2] += len(prefix) + 1
                paths[v] = 0, self.identity, prefix, powers
            steps, value, prefix, powers = paths[v]
            for u, edge in reversed(trail):
                if u == v:
                    steps, value = 0, self.identity
                else:
                    steps += 1
                    value = join(edge, value)
                    paths[u] = steps, value, prefix, powers

        steps, value, prefix, powers = paths[state]
        laps, tail = divmod(count - steps, len(prefix))
        while len(powers) < laps.bit_length():
            powers.append(join(powers[-1], powers[-1]))
            bucket[2] += 1
        while laps:
            bit = laps & -laps
            value = join(value, powers[bit.bit_length() - 1])
            laps -= bit
        end, rest = prefix[tail]
        return end, join(value, rest) if tail else value

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = index, count, state
        answer = self.runs.get(key)
        if answer is not None:
            return answer
        bucket = self.powers.get(index)
        if bucket is None:
            self.powers[index] = bucket = [{}, {}, 0]
        memo, paths, extra = bucket
        old = len(memo) + len(paths) + extra
        if count >= self.long_run:
            answer = self._long(index, bucket, count, state)
        else:
            answer = self._short(index, memo, count, state)
        size = len(memo) + len(paths) + bucket[2]
        self.entries += size - old
        if self.entries > self.limit:
            if size <= self.limit:
                self.powers = {index: bucket}
                self.entries = size
            else:
                self.powers.clear()
                self.entries = 0
        if len(self.runs) == 512:
            self.runs.clear()
        self.runs[key] = answer
        return answer
