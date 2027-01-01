"""Incremental ordered scans with checked absorption and state boundaries."""

from bisect import bisect_left, bisect_right


class _Track:
    """A frequently edited interval with one incoming state."""

    def __init__(self, owner, key):
        lo, hi, state = self.key = key
        w = owner.width
        count = (hi - lo + w - 1) // w
        self.base = base = 1 << (count - 1).bit_length()
        self.tree = tree = [None] * (2 * base)
        self.boundaries = [state]
        for i, a in enumerate(range(lo, hi, w)):
            tree[base + i] = result = owner.raw(a, min(a + w, hi), state)
            state = result[0]
            self.boundaries.append(state)
        for i in range(base - 1, 0, -1):
            tree[i] = self._combine(i, owner.join)
        self.pending = {}
        self.stale = set()
        self.alternates = {}
        self.slots = max(1, min(w, 4096 // count))
        self.pivot = None
        self.cuts = {}
        self.wait = 0

    def _combine(self, i, join):
        left, right = self.tree[2 * i], self.tree[2 * i + 1]
        if right is None:
            return left
        return right[0], join(left[1], right[1])

    def _admit(self, join):
        # A projection at a parent does NOT prove absorption of its leaves.
        # Check them individually in concatenation order around the witness.
        tree = self.tree
        witness = tree[1][1]
        i, start, stop = 1, 0, self.base
        while i < self.base:
            mid = (start + stop) // 2
            right = tree[2 * i + 1]
            if tree[2 * i][1] is witness:
                i, stop = 2 * i, mid
            elif right is not None and right[1] is witness:
                i, start = 2 * i + 1, mid
            else:
                break
        count = len(self.boundaries) - 1
        stop = min(count, stop)
        if not start and stop == count:
            return
        for j in range(self.base + start - 1, self.base - 1, -1):
            if join(tree[j][1], witness) is not witness:
                return
        for j in range(self.base + stop, self.base + count):
            if join(witness, tree[j][1]) is not witness:
                return
        self.pivot = start, stop

    def _verify(self, owner):
        # Each certified piece has a known incoming and outgoing state.
        # Refine just the touched pieces, without keeping their contributions.
        lo, hi, _ = self.key
        pivot, stop = self.pivot
        w = owner.width
        witness = self.tree[1][1]
        edits = sorted(self.pending)
        k = bisect_left(edits, lo + pivot * w)
        if k < len(edits) and edits[k] < lo + stop * w:
            return False
        edits[:k] = reversed(edits[:k])
        join = owner.join
        a = b = lo
        for pos in edits:
            if a <= pos < b:
                continue
            page = (pos - lo) // w
            cuts = self.cuts.get(page)
            if cuts is None:
                start = lo + page * w
                cuts = [(start, self.boundaries[page]),
                        (min(hi, start + w), self.boundaries[page + 1])]
                self.cuts[page] = cuts
            j = bisect_right(cuts, (pos, owner.states))
            a, state = cuts[j - 1]
            b, end = cuts[j]
            if b == a + 1:
                q, value = owner.raw(a, b, state)
                if q != end:
                    return False
            else:
                mid = (a + b) // 2
                s, x = owner.raw(a, mid, state)
                q, y = owner.raw(mid, b, s)
                if q != end:
                    return False
                if page < pivot:
                    if join(y, witness) is not witness:
                        return False
                    value = x
                else:
                    if join(witness, x) is not witness:
                        return False
                    value = y
                cuts.insert(j, (mid, s))
            test = join(value, witness) if page < pivot else join(witness, value)
            if test is not witness:
                return False
        return True

    def _repair(self, owner):
        lo, hi, _ = self.key
        w, base, tree, states = owner.width, self.base, self.tree, self.boundaries
        parents = set()
        done = -1
        for i in sorted(self.stale):
            if i <= done:
                continue
            # An outgoing state change invalidates the next page's input.
            incoming = states[i]
            while i < len(states) - 1:
                old = tree[base + i]
                if i in self.stale:
                    self.alternates.pop(i, None)
                    fresh = None
                else:
                    # The items are intact. Only the incoming state changed.
                    versions = self.alternates.setdefault(i, {})
                    fresh = versions.pop(incoming, None)
                    if len(versions) >= self.slots:
                        versions.clear()
                    versions[states[i]] = old
                states[i] = incoming
                if fresh is None:
                    a = lo + i * w
                    fresh = owner.raw(a, min(a + w, hi), incoming)
                changed = fresh[0] != states[i + 1]
                if changed or fresh[1] is not old[1]:
                    tree[base + i] = fresh
                    parents.add((base + i) // 2)
                done = i
                if not changed:
                    break
                i += 1
                incoming = fresh[0]
            else:
                states[-1] = incoming
        while parents:
            above = set()
            for i in parents:
                old = tree[i]
                fresh = self._combine(i, owner.join)
                if fresh[0] != old[0] or fresh[1] is not old[1]:
                    tree[i] = fresh
                    if i != 1:
                        above.add(i // 2)
            parents = above

    def answer(self, owner):
        if not self.pending:
            return self.tree[1]
        lo = self.key[0]
        self.stale.update((i - lo) // owner.width for i in self.pending)
        if self.pivot is not None:
            if self._verify(owner):
                self.pending.clear()
                return self.tree[1]
            self.pivot = None
            self.cuts.clear()
            self.wait = self.base.bit_length()
        old = self.tree[1]
        self._repair(owner)
        self.stale.clear()
        self.pending.clear()
        if self.wait:
            self.wait -= 1
        elif self.tree[1] is old:
            self.wait = self.base.bit_length()
            self._admit(owner.join)
        return self.tree[1]


class _Atom:
    """One fixed offset. Cache short jumps, and square a whole cycle for long runs."""

    def __init__(self, index):
        self.index = index
        self.jumps = {}
        self.tails = {}
        self.cycles = {}
        self.recent = {}
        self.power_count = self.size = 0

    def _jump(self, owner, state, bit):
        key = state, bit
        hit = self.jumps.get(key)
        if hit is not None:
            return hit
        if not bit:
            result = owner.scan((owner.data[self.index],), self.index, state)
        else:
            q, a = self._jump(owner, state, bit - 1)
            r, b = self._jump(owner, q, bit - 1)
            result = r, owner.join(a, b)
        self.jumps[key] = result
        return result

    def _walk(self, owner, state, count):
        if not count:
            return state, owner.identity
        bit = count.bit_length() - 1
        result = self._jump(owner, state, bit)
        count -= 1 << bit
        while count:
            bit = count.bit_length() - 1
            q, value = self._jump(owner, result[0], bit)
            result = q, owner.join(result[1], value)
            count -= 1 << bit
        return result

    def _long(self, owner, state, count):
        if state not in self.tails:
            seen = {}
            q = state
            while q not in seen:
                seen[q] = len(seen)
                q = self._jump(owner, q, 0)[0]
            m = seen[q]
            period = len(seen) - m
            for s, offset in seen.items():
                self.tails[s] = max(0, m - offset), period
        prefix, period = self.tails[state]
        entry, value = self._walk(owner, state, prefix)
        times, rest = divmod(count - prefix, period)
        # Cycle products depend on their starting state even on the same cycle.
        powers = self.cycles.get(entry)
        if powers is None:
            self.cycles[entry] = powers = [self._walk(owner, entry, period)[1]]
            self.power_count += 1
        while len(powers) < times.bit_length():
            powers.append(owner.join(powers[-1], powers[-1]))
            self.power_count += 1
        while times:
            bit = times.bit_length() - 1
            value = owner.join(value, powers[bit])
            times -= 1 << bit
        if not rest:
            return entry, value
        end, suffix = self._walk(owner, entry, rest)
        return end, owner.join(value, suffix)

    def run(self, owner, count, state):
        key = state, count
        answer = self.recent.get(key)
        if answer is None:
            if count > 2 * owner.states:
                answer = self._long(owner, state, count)
            else:
                answer = self._walk(owner, state, count)
            if len(self.recent) >= 64:
                self.recent.clear()
            self.recent[key] = answer
            # Charge the entries actually built, including rotated cycle powers.
            size = len(self.recent) + len(self.jumps) + len(self.tails) + self.power_count
            owner.used += size - self.size
            self.size = size
            if owner.used > owner.budget:
                owner.atoms = {self.index: self}
                owner.used = size
        return answer


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.budget = max(16384, 128 * states)
        self.clear()

    def clear(self):
        self.track = None
        self.recent = {}
        self.tiles = {}
        self.arms = {}
        self.atoms = {}
        self.used = 0
        self.warm = False

    def raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _tile(self, i):
        if i not in self.tiles:
            a = i * self.width
            self.tiles[i] = self.raw(a, a + self.width, 0)[1]
        return self.tiles[i]

    def _range(self, lo, hi):
        # Lazily extend disjoint suffixes and prefixes about a binary midpoint.
        w, join = self.width, self.join
        first, last = (lo + w - 1) // w, hi // w - 1
        if first == last:
            value = self._tile(first)
        else:
            bit = (first ^ last).bit_length() - 1
            mid = (last >> bit) << bit
            pair = self.arms.get(mid)
            if pair is None:
                self.arms[mid] = pair = [], []
            left, right = pair
            while len(left) < mid - first:
                x = self._tile(mid - len(left) - 1)
                left.append(join(x, left[-1]) if left else x)
            while len(right) <= last - mid:
                x = self._tile(mid + len(right))
                right.append(join(right[-1], x) if right else x)
            value = join(left[mid - first - 1], right[last - mid])
        if first * w > lo:
            value = join(self.raw(lo, first * w, 0)[1], value)
        if (last + 1) * w < hi:
            value = join(value, self.raw((last + 1) * w, hi, 0)[1])
        return 0, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        if self.track is not None and self.track.key == key:
            try:
                return self.track.answer(self)
            except BaseException:
                self.track = None
                raise
        hit = self.recent.get(key)
        if hit is not None:
            return hit
        long = hi - lo >= 2 * self.width
        if long and key in self.recent:  # a previously answered range was edited
            self.track = _Track(self, key)
            del self.recent[key]
            return self.track.tree[1]
        if long and self.warm and self.states == 1:
            answer = self._range(lo, hi)
        else:
            answer = self.raw(lo, hi, state)
            if long:
                self.warm = True
        if len(self.recent) >= 64:
            self.recent.clear()
        self.recent[key] = answer
        return answer

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            self.atoms[index] = atom = _Atom(index)
        return atom.run(self, count, state)

    def _trim(self, pages):
        if self.tiles.keys() <= pages:
            self.tiles.clear()
            self.arms.clear()
            return
        count = len(self.data) // self.width
        for page in pages:
            if page not in self.tiles:
                continue
            del self.tiles[page]
            size = 1
            while size < count:
                mid = (page & -(size * 2)) + size
                pair = self.arms.get(mid)
                if pair is not None:
                    if page < mid:
                        del pair[0][mid - page - 1:]
                    else:
                        del pair[1][page - mid:]
                size *= 2

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        track = self.track
        changed = []
        # Only integer positions are used as keys. Last write wins.
        for pos, item in dict(edits).items():
            old = self.data[pos]
            if old is item:
                continue
            self.data[pos] = item
            changed.append(pos)
            atom = self.atoms.pop(pos, None)
            if atom is not None:
                self.used -= atom.size
            if track is not None and track.key[0] <= pos < track.key[1]:
                if pos in track.pending and track.pending[pos] is item:
                    del track.pending[pos]
                else:
                    track.pending.setdefault(pos, old)
        if not changed:
            return
        if self.tiles:
            self._trim({p // self.width for p in changed})
        if self.recent:
            changed.sort()
            for key in self.recent:
                i = bisect_left(changed, key[0])
                if i < len(changed) and changed[i] < key[1]:
                    self.recent[key] = None


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
