"""Demand-driven interval summaries and two-sided cycle decomposition."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan = scan
        self.join = join
        self.zero = identity
        self.single = states == 1
        self.width = width
        self.blocks = (len(items) + width - 1) // width
        self.base = 1 << max(0, self.blocks - 1).bit_length()
        self.budget = max(1024, 4 * self.blocks)
        self.clear()

    def clear(self):
        self.atoms = {}
        self.recent = {}
        self.cold = []
        self.traffic = 0
        self.patch = self.frame = None
        self.active = self.quiet = False
        self._drop_index()

    def _drop_index(self):
        self.nodes = {}
        self.entries = 0
        self.wings = {}
        self.extent = 0

    def _scan(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _node(self, i, state):
        # Heap numbering. Even and odd siblings are left and right children.
        slot = self.nodes.get(i)
        if slot is not None:
            if self.single:
                return slot
            hit = slot.get(state)
            if hit is not None:
                return hit
        if i >= self.base:
            lo = (i - self.base) * self.width
            pair = self._scan(lo, lo + self.width, state)
        else:
            pair = self._node(2 * i, state)
            right = 2 * i + 1
            # A padded subtree may end before its right child starts.
            if right * (self.base >> i.bit_length()) < self.base + self.blocks:
                q, value = self._node(right, pair[0])
                pair = q, self.join(pair[1], value)
        if self.single:
            self.nodes[i] = pair
        elif slot is None:
            self.nodes[i] = {state: pair}
        else:
            slot[state] = pair
        self.entries += 1
        return pair

    def _center(self, first, stop):
        # Grow a suffix and a prefix outwards from the highest dyadic split.
        # There is just one such split for any two different endpoint blocks.
        size = 1 << ((first ^ (stop - 1)).bit_length() - 1)
        mid = (stop - 1) & -size
        wings = self.wings.get(mid)
        if wings is None:
            wings = self.wings[mid] = ([], [])
        left, right = wings
        a, b = mid - first, stop - mid
        while len(left) < a:
            x = self._node(self.base + mid - len(left) - 1, 0)[1]
            left.append(self.join(x, left[-1]) if left else x)
            self.extent += 1
        while len(right) < b:
            x = self._node(self.base + mid + len(right), 0)[1]
            right.append(self.join(right[-1], x) if right else x)
            self.extent += 1
        return 0, self.join(left[a-1], right[b-1])

    def _cover(self, first, stop, state):
        # Discover the cover from both ends. Delay the right side until its
        # incoming states are known, then consume it from left to right.
        i, j = self.base + first, self.base + stop
        suffix = []
        pair = None
        while i < j:
            if i & 1:
                state, value = self._node(i, state)
                pair = state, value if pair is None else self.join(pair[1], value)
                i += 1
            if j & 1:
                j -= 1
                suffix.append(j)
            i //= 2
            j //= 2
        for node in reversed(suffix):
            state, value = self._node(node, state)
            pair = state, value if pair is None else self.join(pair[1], value)
        return pair

    def _range(self, lo, hi, state):
        if lo == 0 and hi == len(self.data):
            return self._node(1, state)
        width = self.width
        a = (lo + width - 1) // width
        b = self.blocks if hi == len(self.data) else hi // width
        prefix = None
        if lo < a * width:
            prefix = self._scan(lo, a * width, state)
            state = prefix[0]
        if self.single and self.quiet and b - a >= 2:
            state, total = self._center(a, b)
        else:
            state, total = self._cover(a, b, state)
        if prefix is not None:
            total = self.join(prefix[1], total)
        if b * width < hi:
            state, value = self._scan(b * width, hi, state)
            total = self.join(total, value)
        return state, total

    def _piece(self, lo, hi):
        if lo == hi:
            return None
        if hi - lo < 2 * self.width:
            return self._scan(lo, hi, 0)
        return self._range(lo, hi, 0)

    def _patched(self, lo, hi):
        # Repeated writes to one small region. Keep both exterior folds,
        # paid for only if the next request has the same two boundaries.
        key = lo, hi, self.patch
        if self.frame is None or self.frame[0] != key:
            self.frame = (key,)
            return self._range(lo, hi, 0)
        a, b = self.patch
        if len(self.frame) == 1:
            self.frame = key, self._piece(lo, a), self._piece(b, hi)
        _, left, right = self.frame
        value = self._scan(a, b, 0)[1]
        if left is not None:
            value = self.join(left[1], value)
        if right is not None:
            value = self.join(value, right[1])
        return 0, value

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.zero
        key = lo, hi, state
        pair = self.recent.get(key)
        if pair is not None:
            return pair
        if hi - lo < 2 * self.width:
            pair = self._scan(lo, hi, state)
        else:
            if not self.active:
                self.traffic += hi - lo
                self.active = self.traffic > len(self.data)
                for left, right in self.cold:
                    if min(hi, right) - max(lo, left) >= self.width:
                        self.active = True
                        break
                if len(self.cold) == 4:
                    self.cold.pop(0)
                self.cold.append((lo, hi))
            if self.active:
                if self.patch and lo <= self.patch[0] and self.patch[1] <= hi:
                    pair = self._patched(lo, hi)
                else:
                    pair = self._range(lo, hi, state)
                if self.entries > self.budget:
                    self._drop_index()
                elif self.extent > self.budget:
                    self.wings = {}
                    self.extent = 0
            else:
                pair = self._scan(lo, hi, state)
            self.quiet = True
        if len(self.recent) == 128:
            self.recent.clear()
        self.recent[key] = pair
        return pair

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        touched = set()
        for i, item in edits:
            if self.data[i] is item:
                continue
            self.data[i] = item
            if self.atoms:
                self.atoms.pop(i, None)
            touched.add(i // self.width)
        if not touched:
            return
        self.recent.clear()
        self.quiet = False
        zone = None
        if self.single and len(touched) == 1:
            if len(edits) == 1:
                i = edits[0][0]
                zone = i, i + 1
            else:
                a = next(iter(touched)) * self.width
                zone = a, min(a + self.width, len(self.data))
        if zone != self.patch:
            self.patch, self.frame = zone, None
        if 2 * len(touched) >= self.blocks:
            self._drop_index()
            self.active = False
            self.cold.clear()
            self.traffic = 0
            return
        # Interval tables depend on both sides of their split. Retire them
        # together, keeping the leaf and tree cache valid outside edit paths.
        if self.wings:
            self.wings = {}
            self.extent = 0
        for block in touched:
            i = self.base + block
            while i in self.nodes:
                slot = self.nodes.pop(i)
                self.entries -= 1 if self.single else len(slot)
                i //= 2

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.zero
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) == 64:
                self.atoms.clear()
            atom = self.atoms[index] = _Atom(index, (self.data[index],))
        if count == 1:
            return atom.step(state, self.scan)
        key = state, count
        hit = atom.answers.get(key)
        if hit is None:
            hit = atom.reduce(state, count, self.scan, self.join, self.zero)
            if len(atom.answers) == 128:
                atom.answers.clear()
            atom.answers[key] = hit
        return hit


class _Atom:
    def __init__(self, index, item):
        self.index, self.item = index, item
        self.steps = {}
        self.routes = {}
        self.answers = {}

    def step(self, state, scan):
        pair = self.steps.get(state)
        if pair is None:
            pair = self.steps[state] = scan(self.item, self.index, state)
        return pair

    def _discover(self, state, count, scan, join, zero):
        path, seen = [], {}
        q = state
        while q not in self.routes and q not in seen:
            if len(path) == count:
                return
            seen[q] = len(path)
            path.append(q)
            q = self.step(q, scan)[0]

        if q in seen:
            # Choose the first repeated state as the origin of this cycle.
            prefixes = [(q, zero)]
            for v in path[seen[q]:]:
                end, value = self.steps[v]
                if len(prefixes) > 1:
                    value = join(prefixes[-1][1], value)
                prefixes.append((end, value))
            lap = prefixes.pop()[1]
            self.routes[q] = 0, zero, (prefixes, [lap], {})

        # Every other state has a forward route to that same origin.
        for v in reversed(path):
            if v == q:
                continue
            end, value = self.steps[v]
            length, tail, cycle = self.routes[end]
            if length:
                value = join(value, tail)
            self.routes[v] = length + 1, value, cycle

    def reduce(self, state, count, scan, join, zero):
        if state not in self.routes and count > 4:
            self._discover(state, count, scan, join, zero)
        route = self.routes.get(state)
        if route is None or count < route[0]:
            q, value = self.step(state, scan)
            for _ in range(1, count):
                q, delta = self.step(q, scan)
                value = join(value, delta)
            return q, value

        distance, head, cycle = route
        prefixes, powers, laps = cycle
        turns, rest = divmod(count - distance, len(prefixes))
        end, tail = prefixes[rest]
        if not turns:
            if not rest:
                return end, head
            return end, join(head, tail) if distance else tail
        if turns in laps:
            value = laps[turns]
        else:
            level = turns.bit_length() - 1
            while len(powers) <= level:
                powers.append(join(powers[-1], powers[-1]))
            value = powers[level]
            bits = turns ^ (1 << level)
            while bits:
                level = bits.bit_length() - 1
                value = join(value, powers[level])
                bits ^= 1 << level
            if len(laps) == 16:
                laps.clear()
            laps[turns] = value
        if distance:
            value = join(head, value)
        if rest:
            value = join(value, tail)
        return end, value
