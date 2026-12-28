"""Online folds with shared range summaries and per-item orbit indexing."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Index(items, scan, join, identity, width, states)


class _Index:
    def __init__(self, data, scan, join, identity, width, states):
        self.data = data
        self.n = len(data)
        self.scan, self.join, self.identity = scan, join, identity
        self.states = states
        self.width = max(16, width, (self.n + 8191) // 8192)
        self.blocks = (self.n + self.width - 1) // self.width
        self.run_limit = max(8192, 12 * states)
        self.clear()

    def clear(self):
        self.windows = {}
        self.edges = {}
        self.credit = self.n
        self.stable = 0
        self.full = self.spans = None
        self.levels = []
        self.dirty = set()
        self.pivot = -1
        self.patch = None
        self.outside = {}
        self.atoms = {}
        self.runs = {}
        self.built = 0

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        if type(data) is tuple:
            self.data = data = list(data)
        dirty, atoms = self.dirty, self.atoms
        touched = False
        for i, value in edits:
            if data[i] is value:
                continue
            touched = True
            data[i] = value
            dirty.add(i // self.width)
            if atoms and atoms.pop(i, None) is not None:
                self.runs.clear()
        if not touched:
            return
        self.windows.clear()
        self.edges.clear()
        self.full = self.spans = None
        self.patch = None
        if len(dirty) != 1 or self.pivot not in dirty:
            self.pivot = -1
            self.outside.clear()
        self.stable = self.n * self.blocks.bit_length()
        if 2 * len(dirty) >= self.blocks:
            self.levels = []
            self.credit = self.n
            dirty.clear()

    def query(self, lo, hi, state=0):
        length = hi - lo
        if not length:
            return state, self.identity
        if self.states == 1 and length == self.n:
            if self.full is None:
                if self.blocks == 1 or self.credit > 0:
                    self.credit = 0
                    self.full = self.scan(tuple(self.data), 0, 0)
                elif self.spans is not None:
                    self.full = self._window(0, hi)
                else:
                    self._refresh(True)
                    if self.patch is None:
                        self.full = (0, self.levels[-1][0])
                    else:
                        self.full = (0, self._patched(0, self.blocks))
            return self.full

        key = lo, hi, state
        memo = self.windows
        pair = memo.get(key)
        if pair is not None:
            return pair
        if self.states == 1 and length >= 2 * self.width:
            if self.credit > 0:
                self.credit -= length
            if self.stable > 0:
                self.stable -= length
            if self.credit <= 0:
                if not self.levels or (self.dirty and self.patch is None):
                    self._refresh(self.stable > 0)
                pair = self._window(lo, hi)
        if pair is None:
            pair = self.scan(tuple(self.data[lo:hi]), lo, state)
        if len(memo) >= 256:
            memo.clear()
        memo[key] = pair
        return pair

    def _refresh(self, tree):
        # The two policies share leaves. Recompute dirty blocks once.
        data, w, scan, join = self.data, self.width, self.scan, self.join
        levels, changed = self.levels, self.dirty
        if tree and len(levels) > 1 and len(changed) == 1:
            pivot = next(iter(changed))
            if self.pivot == pivot:
                # Keep the old spine dirty. No cover may use it while patched.
                if self.patch is None:
                    p = pivot*w
                    self.patch = scan(tuple(data[p:p+w]), p, 0)
                return
            self.pivot = pivot
        if not levels:
            row = [scan(tuple(data[p:p+w]), p, 0)[1] for p in range(0, self.n, w)]
            levels.append(row)
        else:
            row = levels[0]
            for i in changed:
                p = i*w
                row[i] = scan(tuple(data[p:p+w]), p, 0)[1]
        if tree and len(levels) == 1:
            while len(row) > 1:
                above = [join(row[j-1], row[j]) for j in range(1, len(row), 2)]
                if len(row) & 1:
                    above.append(row[-1])
                levels.append(above)
                row = above
        elif len(levels) > 1 and changed:
            level = 1
            while len(changed) > 1:
                above = levels[level]
                changed = {i >> 1 for i in changed}
                for i in changed:
                    j = i+i
                    above[i] = join(row[j], row[j+1]) if j+1 < len(row) else row[j]
                row = above
                level += 1
            i = next(iter(changed))
            while level < len(levels):
                above = levels[level]
                j = i & ~1
                i >>= 1
                above[i] = join(row[j], row[j+1]) if j+1 < len(row) else row[j]
                row = above
                level += 1
        self.dirty.clear()

    def _cover(self, pos, stop):
        # Maximal aligned subtrees of a nonempty block interval.
        first, levels, join = pos, self.levels, self.join
        while pos < stop:
            step = 1 << ((stop-pos).bit_length()-1)
            if pos and (pos & -pos) < step:
                step = pos & -pos
            level = step.bit_length()-1
            part = levels[level][pos >> level]
            value = part if pos == first else join(value, part)
            pos += step
        return value

    def _patched(self, first, stop):
        mid, saved = self.pivot, self.outside
        if not first <= mid < stop:
            return self._cover(first, stop)
        value = self.patch[1]
        if first < mid:
            if first not in saved:
                saved[first] = self._cover(first, mid)
            value = self.join(saved[first], value)
        if mid+1 < stop:
            if stop not in saved:
                saved[stop] = self._cover(mid+1, stop)
            value = self.join(value, saved[stop])
        return value

    def _window(self, lo, hi):
        w, levels, join = self.width, self.levels, self.join
        first = (lo + w - 1) // w
        stop = hi // w
        p, q = first*w, stop*w
        last = stop-1
        cells = levels[0]
        if self.patch is not None:
            value = self._patched(first, stop)
        elif first == last:
            value = cells[first]
        elif self.stable > 0:
            value = self._cover(first, stop)
        else:
            # Disjoint sparse table, grown only at visited split points.
            if self.spans is None:
                self.spans = [None] * self.blocks
            shift = (first ^ last).bit_length()-1
            mid = (last >> shift) << shift
            if self.spans[mid] is None:
                self.spans[mid] = [cells[mid-1]], [cells[mid]]
            before, after = self.spans[mid]
            a, b = mid-1-first, last-mid
            if a >= len(before):
                for i in range(mid-len(before)-1, first-1, -1):
                    before.append(join(cells[i], before[-1]))
            if b >= len(after):
                for i in range(mid+len(after), last+1):
                    after.append(join(after[-1], cells[i]))
            left = before[a]
            right = after[b]
            if len(self.edges) >= 1024:
                self.edges.clear()
            if lo < p:
                hit = self.edges.get(lo)
                if hit is None or hit[0] != mid:
                    left = join(self.scan(tuple(self.data[lo:p]), lo, 0)[1], left)
                    self.edges[lo] = mid, left
                else:
                    left = hit[1]
            if q < hi:
                hit = self.edges.get(~hi)
                if hit is None or hit[0] != mid:
                    right = join(right, self.scan(tuple(self.data[q:hi]), q, 0)[1])
                    self.edges[~hi] = mid, right
                else:
                    right = hit[1]
            return 0, join(left, right)
        if lo < p:
            left = self.scan(tuple(self.data[lo:p]), lo, 0)[1]
            value = join(left, value)
        if q < hi:
            right = self.scan(tuple(self.data[q:hi]), q, 0)[1]
            value = join(value, right)
        return 0, value

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.identity
        key = index, count, state
        memo = self.runs
        answer = memo.get(key)
        if answer is not None:
            return answer
        if self.built > self.run_limit:
            self.atoms.clear()
            memo.clear()
            self.built = 0
        atom = self.atoms.get(index)
        if atom is None:
            atom = self.atoms[index] = ((self.data[index],), {}, {})
        item, rows, routes = atom
        route = routes.get(state)
        if route is None and count > self.states:
            route = self._route(index, item, rows, routes, state)
        if route is not None and count >= route[0]:
            distance, value, parts, powers = route
            have = distance > 0
            laps, rest = divmod(count-distance, len(parts))
            join = self.join
            while len(powers) < laps.bit_length():
                powers.append(join(powers[-1], powers[-1]))
                self.built += 1
            while laps:
                j = laps.bit_length()-1
                value = join(value, powers[j]) if have else powers[j]
                have = True
                laps -= 1 << j
            end, tail = parts[rest]
            if rest:
                value = join(value, tail) if have else tail
            answer = end, value
        elif count == 1:
            row = rows.get(state)
            if row is None:
                rows[state] = row = [self.scan(item, index, state)]
                self.built += 1
            answer = row[0]
        else:
            answer = self._short(item, index, rows, state, count)
        if len(memo) >= 1024:
            memo.clear()
        memo[key] = answer
        return answer

    def _route(self, index, item, rows, routes, start):
        # Follow new edges up to a known route or the first repeated state.
        seen = {}
        path = []
        q = start
        while q not in routes and q not in seen:
            seen[q] = len(path)
            path.append(q)
            row = rows.get(q)
            if row is None:
                rows[q] = row = [self.scan(item, index, q)]
                self.built += 1
            q = row[0][0]

        join = self.join
        if q in routes:
            distance, value, parts, powers = routes[q]
        else:
            # Store every proper prefix from one common cycle anchor.
            parts = []
            value = self.identity
            for node in path[seen[q]:]:
                parts.append((node, value))
                step = rows[node][0][1]
                value = step if len(parts) == 1 else join(value, step)
            powers = [value]
            self.built += len(parts)+1
            distance = 0

        # Prepend edges, stopping the backward fold at the anchor itself.
        for node in reversed(path):
            if node == q:
                distance, value = 0, self.identity
            else:
                step = rows[node][0][1]
                value = join(step, value) if distance else step
                distance += 1
            routes[node] = distance, value, parts, powers
        self.built += len(path)
        return routes[start]

    def _short(self, item, index, rows, state, count):
        # Iterative binary lifting. A frame needs only a row and its
        # desired level. Its last ready jump starts the missing right half.
        stack = []
        join = self.join
        first = True
        while count:
            goal = count.bit_length()-1
            count -= 1 << goal
            row = rows.get(state)
            while True:
                if row is None:
                    rows[state] = row = [self.scan(item, index, state)]
                    self.built += 1
                if len(row) <= goal:
                    stack.append((row, goal))
                    goal = len(row)-1
                    state = row[-1][0]
                    row = rows.get(state)
                    continue
                state, value = row[goal]
                if not stack:
                    break
                row, goal = stack.pop()
                row.append((state, join(row[-1][1], value)))
                self.built += 1
            total = value if first else join(total, value)
            first = False
        return state, total
