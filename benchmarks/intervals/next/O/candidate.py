"""Online interval summaries with locally certified suffix results."""


def _certify(stream, join):
    """Record every suffix of every prefix, or decline this whole table."""
    atoms = []
    rows = []
    mask = 0
    for end, pair in enumerate(stream):
        value = pair[1]
        while mask:
            last = mask.bit_length() - 1
            old = atoms[last][1]
            combined = join(old, value)
            if combined is old:
                # Every earlier start can keep its answer by associativity.
                break
            if combined is not value:
                return None
            # This entire group of starts acquires the incoming result.
            mask ^= 1 << last
        mask |= 1 << end
        atoms.append(pair)
        rows.append(mask)
    return atoms, rows


def _lookup(table, lo, hi):
    atoms, rows = table
    live = rows[hi - 1] >> lo
    return atoms[lo + (live & -live).bit_length() - 1]


def _merge(left, right, join):
    if left is None:
        return right
    if right is None:
        return left
    value = join(left[1], right[1])
    if value is left[1]:
        return left
    if value is right[1]:
        return right
    return 0, value


class _Blocks:
    """Stateless complete blocks. Fall back to ordered tree products."""

    def __init__(self, view, width):
        self.width = width
        leaves = [view.raw(i, i + width, 0) for i in range(0, len(view.data), width)]
        self.count = len(leaves)
        self.offset = 1 << (self.count - 1).bit_length()
        self.dirty = set()
        self.table = None
        if not view.edited and self.count <= 2048:
            self.table = _certify(leaves, view.join)
        if self.table is None:
            self.build(leaves, view.join)

    def build(self, leaves, join):
        start = self.offset
        tree = [None] * (2 * start)
        tree[start:start + self.count] = leaves
        for p in range(start - 1, 0, -1):
            tree[p] = _merge(tree[2*p], tree[2*p + 1], join)
        self.tree = tree

    def repair(self, view):
        if self.table is not None:
            leaves = self.table[0]
            self.table = None
            self.build(leaves, view.join)
        tree, w = self.tree, self.width
        parents = set()
        for b in self.dirty:
            p = self.offset + b
            pair = view.raw(b * w, (b + 1) * w, 0)
            if pair[1] is not tree[p][1]:
                tree[p] = pair
                if p > 1:
                    parents.add(p >> 1)
        self.dirty.clear()
        # Once the paths meet, propagate one change without more sets.
        while parents:
            if len(parents) == 1:
                p = parents.pop()
                while p:
                    pair = _merge(tree[2*p], tree[2*p + 1], view.join)
                    if pair[1] is tree[p][1]:
                        break
                    tree[p] = pair
                    p >>= 1
                break
            above = set()
            for p in parents:
                pair = _merge(tree[2*p], tree[2*p + 1], view.join)
                if pair[1] is not tree[p][1]:
                    tree[p] = pair
                    if p > 1:
                        above.add(p >> 1)
            parents = above

    def range(self, lo, hi, view):
        if self.dirty:
            self.repair(view)
        if self.table is not None:
            return _lookup(self.table, lo, hi)
        tree = self.tree
        if lo == 0 and hi == self.count:
            return tree[1]
        lo += self.offset
        hi += self.offset
        left = right = None
        while lo < hi:
            if lo & 1:
                left = _merge(left, tree[lo], view.join)
                lo += 1
            if hi & 1:
                hi -= 1
                right = _merge(tree[hi], right, view.join)
            lo >>= 1
            hi >>= 1
        return _merge(left, right, view.join)


class _View:
    def __init__(self, base, items, scan, join, identity, width, states):
        self.base = base
        self.data = items
        self.mutable = False
        self.scan, self.join, self.unit = scan, join, identity
        self.width, self.states = width, states
        self.stride = max(16, min(256, width))
        self.run_limit = min(64, max(1, 2048 // states))
        self.clear()

    def clear(self):
        self.edited = False
        self.pages = {}
        self.answers = {}
        self.runs = {}
        self.demand = 0
        self.blocks = self.fallback = None

    def raw(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def window(self, lo, hi):
        # A short interval fits in the two strides starting at its page.
        # Its exact replies have the same local invalidation as its proof.
        page = lo // self.stride
        entry = self.pages.get(page)
        origin = page * self.stride
        if type(entry) is tuple:
            return _lookup(entry, lo - origin, hi - origin)
        if entry is None:
            size = min(len(self.data) - origin, 2 * self.stride)
            entry = self.pages[page] = [16 * size, {}]
        budget, memo = entry
        key = lo, hi
        answer = memo.get(key)
        if answer is not None:
            return answer
        if budget > 0:
            entry[0] = budget - (hi - lo)
            if entry[0] <= 0:
                stop = min(len(self.data), origin + 2 * self.stride)
                singles = (self.scan((self.data[i],), i, 0) for i in range(origin, stop))
                table = _certify(singles, self.join)
                if table is not None:
                    self.pages[page] = table
                    return _lookup(table, lo - origin, hi - origin)
        if len(memo) >= 64:
            memo.clear()
        answer = self.raw(lo, hi, 0)
        memo[key] = answer
        return answer

    def query(self, lo, hi, state=0):
        size = hi - lo
        if not size:
            return state, self.unit
        if self.states == 1 and size <= self.stride:
            return self.window(lo, hi)
        key = lo, hi, state
        answer = self.answers.get(key)
        if answer is not None:
            return answer

        if self.states != 1:
            if size < 2 * self.width:
                answer = self.raw(lo, hi, state)
            else:
                if self.fallback is None:
                    self.fallback = self.base(tuple(self.data), self.scan, self.join,
                                              self.unit, width=self.width, states=self.states)
                answer = self.fallback.query(lo, hi, state)
        else:
            answer = self.long_range(lo, hi)

        if len(self.answers) >= 2048:
            self.answers.clear()
        self.answers[key] = answer
        return answer

    def long_range(self, lo, hi):
        n = len(self.data)
        if self.blocks is None:
            self.demand += hi - lo
            whole = lo == 0 and hi == n
            if self.demand < 2 * n and not (whole and self.edited):
                return self.raw(lo, hi, 0)
            w = self.width if whole else self.stride // 4
            self.blocks = _Blocks(self, w)
        blocks = self.blocks
        w = blocks.width
        first = (lo + w - 1) // w
        stop = blocks.count if hi == n else hi // w
        if first >= stop:
            return self.raw(lo, hi, 0)
        result = blocks.range(first, stop, self)
        if lo < first * w:
            result = _merge(self.raw(lo, first * w, 0), result, self.join)
        if stop * w < hi:
            result = _merge(result, self.raw(stop * w, hi, 0), self.join)
        return result

    def grow(self, index, tracks, state, level):
        powers = tracks.get(state)
        if powers is None:
            powers = [self.scan((self.data[index],), index, state)]
            tracks[state] = powers
        while len(powers) <= level:
            step = len(powers) - 1
            q, a = powers[step]
            other = tracks.get(q)
            if other is None or len(other) <= step:
                other = self.grow(index, tracks, q, step)
            r, b = other[step]
            combined = self.join(a, b)
            if combined is a and q == r:
                # Two adjacent copies give exactly one copy, including
                # state. Induction certifies every larger power here.
                powers.extend([powers[-1]] * (63 - len(powers)))
                break
            powers.append((r, combined))
        return powers

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.unit
        run = self.runs.get(index)
        if run is None:
            if len(self.runs) >= self.run_limit:
                self.runs.clear()
            run = self.runs[index] = ({}, {})
        tracks, exact = run
        key = count, state
        answer = exact.get(key)
        if answer is not None:
            return answer
        level = count.bit_length() - 1
        powers = tracks.get(state)
        if powers is None or len(powers) <= level:
            powers = self.grow(index, tracks, state, level)
        answer = powers[level]
        if level == 0 or powers[1] is powers[0]:
            return answer
        count ^= 1 << level
        while count:
            q, a = answer
            level = count.bit_length() - 1
            powers = tracks.get(q)
            if powers is None or len(powers) <= level:
                powers = self.grow(index, tracks, q, level)
            r, b = powers[level]
            answer = r, self.join(a, b)
            count ^= 1 << level
        if len(exact) >= 256:
            exact.clear()
        exact[key] = answer
        return answer

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if not self.mutable:
            data = self.data = list(data)
            self.mutable = True
        changed = False
        for pos, item in edits:
            if data[pos] is item:
                continue
            changed = True
            data[pos] = item
            if self.pages:
                page = pos // self.stride
                self.pages.pop(page, None)
                self.pages.pop(page - 1, None)
            if self.blocks is not None:
                self.blocks.dirty.add(pos // self.blocks.width)
            if self.runs:
                self.runs.pop(pos, None)
        if changed:
            self.edited = True
            self.answers.clear()
            if self.fallback is not None:
                self.fallback.replace(edits)


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Create an isolated evaluator for trusted valid requests."""
    return _View(base, items, scan, join, identity, width, states)
