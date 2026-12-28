"""Online interval summaries, deferred block repairs and finite-state walks."""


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
        self.grain = max(16, (width + 63) // 64)
        blocks = (self.n + width - 1) // width
        self.size = 1 << max(0, blocks - 1).bit_length()
        self.single = states == 1
        self.limit = max(4096, 4 * self.size, 4 * states)
        self.clear()

    def clear(self):
        self.tree = None
        self.filled = 0
        self.dirty = {}
        self.refined = {}
        self.whole = None
        self.exact = {}
        self.edits = []
        self.runs = {}
        self.steps = 0

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data, dirty = self.data, self.dirty
        for pos, value in edits:
            if data[pos] is value:
                continue
            data[pos] = value
            self.whole = None
            if self.runs:
                self.runs.pop(pos, None)
            if self.tree is not None:
                block = pos // self.width
                # At most 64 dirty bits per block regardless of its width.
                bit = 1 << ((pos - block * self.width) // self.grain)
                dirty[block] = dirty.get(block, 0) | bit
            if self.exact:
                if len(self.edits) == 32:
                    self.exact.clear()
                    self.edits.clear()
                else:
                    self.edits.append(pos)

    def _scan(self, lo, hi, state):
        span = self.data[lo:hi]
        if type(span) is list:
            span = tuple(span)
        return self.scan(span, lo, state)

    def _cat(self, a, b):
        return b[0], self.join(a[1], b[1])

    def _node(self, p, lo, span, state):
        # A populated node always has every real child populated.
        slot = self.tree[p]
        if slot is not None:
            if self.single:
                return slot
            result = slot.get(state)
            if result is not None:
                return result
        if p >= self.size:
            result = self._scan(lo, lo + span, state)
        else:
            half = span >> 1
            result = self._node(2*p, lo, half, state)
            if lo + half < self.n:
                right = self._node(2*p + 1, lo + half, half, result[0])
                result = self._cat(result, right)
        if self.single:
            self.tree[p] = result
        else:
            if slot is None:
                slot = self.tree[p] = {}
            slot[state] = result
            self.filled += 1
        return result

    def _patch(self, lo, hi, bits, branch):
        # Grow at most one new split on a path per repair. Every split
        # retains both halves so later requests need only the changed half.
        chunks = (hi - lo - 1) // self.grain + 1
        if bits.bit_count() == chunks:
            return self._scan(lo, hi, 0), None
        split = chunks >> 1
        mid = lo + split * self.grain
        if branch is None:
            left = self._scan(lo, mid, 0)
            right = self._scan(mid, hi, 0)
            branch = [left, right, None, None]
        else:
            a, b = bits & ((1 << split) - 1), bits >> split
            if a:
                branch[0], branch[2] = self._patch(lo, mid, a, branch[2])
            if b:
                branch[1], branch[3] = self._patch(mid, hi, b, branch[3])
        return self._cat(branch[0], branch[1]), branch

    def _repair(self):
        # The entire single-state tree is present. Repair each affected
        # parent once, after all its affected children are current.
        tree, parts = self.tree, self.refined
        frontier = set()
        for block, bits in self.dirty.items():
            lo = block * self.width
            hi = min(lo + self.width, self.n)
            if hi - lo <= self.grain:
                result = self._scan(lo, hi, 0)
            elif block not in parts:
                parts[block] = None
                result = self._scan(lo, hi, 0)
            else:
                result, parts[block] = self._patch(lo, hi, bits, parts[block])
            p = self.size + block
            if result[1] is not tree[p][1]:
                tree[p] = result
                frontier.add(p >> 1)
        while frontier:
            parents = set()
            for p in frontier:
                left = tree[p * 2]
                right = tree[p * 2 + 1]
                result = left if right is None else self._cat(left, right)
                if result[1] is not tree[p][1]:
                    tree[p] = result
                    if p != 1:
                        parents.add(p >> 1)
            frontier = parents
        self.dirty.clear()

    def _settle(self, full):
        if self.tree is None:
            self.tree = [None] * (2 * self.size)
        elif self.dirty:
            if full and self.single and self.tree[1] is not None:
                self._repair()
                return
            # Other states and partial reads are recomputed on demand.
            tree = self.tree
            for b in self.dirty:
                self.refined.pop(b, None)
                p = b + self.size
                while p and tree[p] is not None:
                    tree[p] = None
                    p >>= 1
            self.dirty.clear()

    def _range(self, lo, hi, state):
        w = self.width
        if hi - lo < 2 * w:
            return self._scan(lo, hi, state)
        full = lo == 0 and hi == self.n
        self._settle(full)
        if full:
            return self._node(1, 0, self.size * w, state)

        first = (lo + w - 1) // w
        end = hi // w
        answer = None
        if first * w > lo:
            answer = self._scan(lo, first * w, state)
            state = answer[0]
        while first < end:
            power = (end - first).bit_length() - 1
            if first:
                power = min(power, (first & -first).bit_length() - 1)
            part = self._node((self.size + first) >> power, first*w, w << power, state)
            answer = part if answer is None else self._cat(answer, part)
            state = part[0]
            first += 1 << power
        if end * w < hi:
            answer = self._cat(answer, self._scan(end * w, hi, state))
        return answer

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        if self.single and lo == 0 and hi == self.n:
            if self.whole is None:
                self.whole = self._range(lo, hi, state)
            return self.whole

        key = lo, hi, state
        stamp = len(self.edits)
        prior = self.exact.get(key)
        if prior is not None:
            start, answer = prior
            if start == stamp:
                return answer
            for j in range(start, stamp):
                if lo <= self.edits[j] < hi:
                    break
            else:
                self.exact[key] = stamp, answer
                return answer
        answer = self._range(lo, hi, state)
        if self.filled > self.limit:
            self.tree = None
            self.dirty.clear()
            self.filled = 0
        if len(self.exact) >= 512:
            self.exact.clear()
            self.edits.clear()
            stamp = 0
        self.exact[key] = stamp, answer
        return answer

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        site = self.runs.get(index)
        if site is None:
            site = self.runs[index] = ({}, {})
        units, paths = site
        if count == 1:
            result = units.get(state)
            if result is None:
                result = units[state] = self._scan(index, index + 1, state)
                self.steps += 1
        else:
            walk = paths.get(state)
            if walk is None:
                walk = paths[state] = _Walk(state, self.identity)
            result = walk.get(self, index, units, count)
        if self.steps > self.limit:
            self.runs.clear()
            self.steps = 0
        return result


class _Walk:
    __slots__ = ("prefix", "seen", "start", "cycle", "powers", "recent")

    def __init__(self, state, identity):
        self.prefix = [(state, identity)]
        self.seen = {state: 0}
        self.cycle = None
        self.recent = {}

    def get(self, owner, index, units, count):
        prefix = self.prefix
        while self.cycle is None and count >= len(prefix):
            state = prefix[-1][0]
            step = units.get(state)
            if step is None:
                step = units[state] = owner._scan(index, index + 1, state)
            prefix.append(step if len(prefix) == 1 else owner._cat(prefix[-1], step))
            owner.steps += 1
            nxt = step[0]
            entry = self.seen.get(nxt)
            if entry is None:
                self.seen[nxt] = len(prefix) - 1
                continue

            self.start = entry
            if entry == 0:
                self.cycle = prefix
            else:
                # The preperiod cannot be subtracted from an opaque result.
                cycle = [(nxt, owner.identity)]
                for j in range(entry, len(prefix) - 1):
                    cycle.append(owner._cat(cycle[-1], units[prefix[j][0]]))
                self.cycle = cycle
            self.powers = [self.cycle[-1]]
            self.seen = None

        if count < len(prefix):
            return prefix[count]
        if count in self.recent:
            return self.recent[count]
        q, tail = divmod(count - self.start, len(self.cycle) - 1)
        powers = self.powers
        while len(powers) < q.bit_length():
            powers.append(owner._cat(powers[-1], powers[-1]))
        answer = prefix[self.start] if self.start else None
        while q:
            k = q.bit_length() - 1
            answer = powers[k] if answer is None else owner._cat(answer, powers[k])
            q ^= 1 << k
        if tail:
            answer = owner._cat(answer, self.cycle[tail])
        if len(self.recent) == 8:
            self.recent.clear()
        self.recent[count] = answer
        return answer
