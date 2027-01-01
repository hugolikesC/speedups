"""An editable interval fold with flat page storage and shared repetition cycles."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    """Create a private evaluator for trusted inputs and pure callbacks."""
    return _Index(items, scan, join, identity, width, states)


class _Step:
    __slots__ = ("first", "powers", "route", "answers")

    def __init__(self, first):
        self.first = first
        self.powers = None
        self.route = None
        self.answers = None


class _Index:
    __slots__ = ("items", "n", "scan", "join", "unit", "single", "states", "initial", "h", "B",
                 "pages", "values", "tags", "whole", "dirty", "recent", "credit",
                 "cross", "room", "runs", "rows", "limit")

    def __init__(self, items, scan, join, identity, width, states):
        self.items = items
        self.n = n = len(items)
        self.scan = scan
        self.join = join
        self.unit = identity
        self.states = states
        self.single = states == 1
        self.limit = max(4096, 8 * states)
        # A power of two *real* leaves. Cut i is floor(i*n/B), even at the end.
        target = (n + n // 2) // width
        self.initial = max(0, min(target, n).bit_length() - 1)
        self.pages = {}
        self.clear()

    def clear(self):
        if not self.pages:
            self.h = self.initial
            self.B = 1 << self.h
        self.values = self.tags = self.whole = None
        self.dirty = []
        self.recent = {}
        self.credit = self.n // 3
        self.cross = {}
        self.room = 2 * self.B
        self.runs = {}
        self.rows = 0

    def _drop(self, i):
        tags, v = self.tags, self.values
        while tags[i]:
            tags[i] = 0
            v[i] = None
            i >>= 1

    def replace(self, edits):
        if not edits:
            return
        pages, h, n, B = self.pages, self.h, self.n, self.B
        tags = self.tags
        changed = False
        for i, value in edits:
            b = (((i + 1) << h) - 1) // n
            lo = b * n >> h
            page = pages.get(b)
            if page is None:
                if self.items[i] is value:
                    continue
                page = pages[b] = list(self.items[lo:(b + 1) * n >> h])
            elif page[i - lo] is value:
                continue
            page[i - lo] = value
            changed = True
            if self.runs:
                self.rows -= len(self.runs.pop(i, ()))
            if tags is not None:
                slot = B + b
                if self.single:
                    if tags[slot]:
                        tags[slot] = 0
                        self.dirty.append(slot)
                elif tags[slot]:
                    self._drop(slot)
        if changed:
            if len(pages) == B:
                self.items = None
            self.recent.clear()
            self.cross = None
            if B == 1:
                self.whole = None

    def _leaf(self, b, state):
        n, h = self.n, self.h
        lo = b * n >> h
        page = self.pages.get(b)
        piece = self.items[lo:(b + 1) * n >> h] if page is None else tuple(page)
        return self.scan(piece, lo, state)

    def _edge(self, lo, hi, b, state):
        page = self.pages.get(b)
        if page is None:
            return self.scan(self.items[lo:hi], lo, state)
        start = b * self.n >> self.h
        return self.scan(tuple(page[lo-start:hi-start]), lo, state)

    def _allocate(self):
        size = 2 * self.B
        self.values = [None] * size
        self.tags = bytearray(size) if self.states <= 255 else [0] * size

    def _fill(self, i, state):
        # A slot stores a bare contribution in the single-state case. For more
        # states keep one complete result and label it with its incoming state.
        v, tags = self.values, self.tags
        if i >= self.B:
            pair = self._leaf(i - self.B, state)
            value = pair[1] if self.single else pair
        else:
            j = i * 2
            a = v[j] if tags[j] == state + 1 else self._fill(j, state)
            s = state if self.single else a[0]
            j += 1
            b = v[j] if tags[j] == s + 1 else self._fill(j, s)
            value = self.join(a, b) if self.single else (b[0], self.join(a[1], b[1]))
        tags[i] = state + 1
        v[i] = value
        return value

    def _repair(self):
        # All leaves have equal depth. Appending parents to this same queue
        # puts them after every child, even when several paths coalesce.
        v, tags, queue = self.values, self.tags, self.dirty
        B, join = self.B, self.join
        for i in queue:
            x = self._leaf(i - B, 0)[1] if i >= B else join(v[2*i], v[2*i+1])
            tags[i] = 1
            if x is not v[i]:
                v[i] = x
                parent = i >> 1
                if tags[parent]:
                    tags[parent] = 0
                    queue.append(parent)
        queue.clear()

    def _all(self):
        B = self.B
        if B == 1:
            if self.whole is None:
                self.whole = self._leaf(0, 0)
            return self.whole
        if self.values is None:
            v = [None] * (2*B)
            join = self.join
            for i in range(B):
                v[B+i] = self._leaf(i, 0)[1]
            for i in range(B-1, 0, -1):
                v[i] = join(v[2*i], v[2*i+1])
            self.values = v
            self.tags = bytearray([1]) * (2*B)
            self.tags[0] = 0
        elif not self.tags[1]:
            self._fill(1, 0)
        if self.whole is None or self.whole[1] is not self.values[1]:
            self.whole = 0, self.values[1]
        return self.whole

    def _between(self, a, b):
        # A hot cut gets two lists of ordered products, growing away from it.
        # No inverse, overlapping product or comparison of payloads is needed.
        span = 1 << (a ^ (b-1)).bit_length()
        if b - a == span:
            return None
        mid = (a & -span) + (span >> 1)
        table = self.cross.get(mid, 0)
        if type(table) is int:
            if span > self.room:
                return None
            credit = table + (mid-a).bit_count() + (b-mid).bit_count() - 2
            if credit < span:
                self.cross[mid] = credit
                return None
            self.room -= span
            table = self.cross[mid] = ([], [])
        left, right = table
        v, tags, join, cut = self.values, self.tags, self.join, self.B + mid
        while len(left) < mid - a:
            i = cut - 1 - len(left)
            x = v[i] if tags[i] else self._fill(i, 0)
            left.append(join(x, left[-1]) if left else x)
        while len(right) < b - mid:
            i = cut + len(right)
            x = v[i] if tags[i] else self._fill(i, 0)
            right.append(join(right[-1], x) if right else x)
        return 0, join(left[mid-a-1], right[b-mid-1])

    def _range(self, lo, hi, state):
        n, h, B = self.n, self.h, self.B
        a = ((lo << h) + n - 1) // n
        b = (((hi + 1) << h) - 1) // n
        if a > b:
            return self._edge(lo, hi, b, state)
        start, stop = a * n >> h, b * n >> h
        first = lo == start
        if not first:
            state, total = self._edge(lo, start, a-1, state)
        if a < b:
            if self.values is None:
                self._allocate()
            elif self.dirty:
                # A partial read need not rescan unrelated changes.
                for i in self.dirty:
                    self.values[i] = None
                    self._drop(i >> 1)
                self.dirty.clear()
                self.whole = None
            v, tags, single, join = self.values, self.tags, self.single, self.join
            pair = self._between(a, b) if single and self.cross is not None and b-a >= 8 else None
            if pair is not None:
                total = pair[1] if first else join(total, pair[1])
                first = False
            else:
                i, end = B + a, B + b
                while i < end:
                    size = i & -i
                    if size > end - i:
                        size = 1 << ((end-i).bit_length() - 1)
                    j = i >> (size.bit_length() - 1)
                    x = v[j] if tags[j] == state + 1 else self._fill(j, state)
                    if not single:
                        state, x = x
                    total = x if first else join(total, x)
                    first = False
                    i += size
        if stop < hi:
            state, x = self._edge(stop, hi, b, state)
            total = x if first else self.join(total, x)
        return state, total

    def query(self, lo, hi, state=0):
        if hi == lo:
            return state, self.unit
        if self.single and lo == 0 and hi == self.n:
            if self.dirty:
                self._repair()
            return self._all()
        key = lo * (self.n + 1) + hi
        if not self.single:
            key = key * self.states + state
        answer = self.recent.get(key)
        if answer is None:
            length = hi - lo
            if not self.pages and (length * self.B < 2 * self.n or
                                   (self.values is None and self.credit > 0)):
                answer = self.scan(self.items[lo:hi], lo, state)
                if self.credit > 0:
                    self.credit -= length
            else:
                # Sustained partial reads can afford a second tier of leaves
                # to halve the amount of raw scanning at their two edges.
                if (self.values is None and self.single and not self.pages
                        and self.n >= 64 * self.B):
                    self.h += 1
                    self.B *= 2
                    self.room = 2 * self.B
                answer = self._range(lo, hi, state)
            if len(self.recent) == 512:
                self.recent.clear()
            self.recent[key] = answer
        return answer

    def _step(self, rows, index, state):
        if self.pages:
            b = (((index + 1) << self.h) - 1) // self.n
            page = self.pages.get(b)
            item = self.items[index] if page is None else page[index - (b * self.n >> self.h)]
        else:
            item = self.items[index]
        step = rows[state] = _Step(self.scan((item,), index, state))
        self.rows += 1
        return step

    def _power(self, rows, index, step, level):
        # Short runs use contiguous vectors of lazily doubled steps.
        if not level:
            return step.first
        powers = step.powers
        if powers is None:
            powers = step.powers = [step.first]
        while len(powers) <= level:
            state, left = powers[-1]
            other = rows.get(state) or self._step(rows, index, state)
            end, right = self._power(rows, index, other, len(powers) - 1)
            powers.append((end, self.join(left, right)))
        return powers[level]

    def _route(self, rows, index, state, step, count):
        # Stop on a known route or the first repeated state. Choose that
        # repeated state as the unique origin of this cycle's power vector.
        path, seen = [], {}
        while step.route is None and state not in seen:
            seen[state] = len(path)
            path.append(step)
            state = step.first[0]
            if len(path) == count and state not in seen:
                return  # No cycle within this request. Keep the one-step answers.
            step = rows.get(state) or self._step(rows, index, state)
        if step.route is None:
            prefix = [(state, self.unit)]
            for i in range(seen[state], len(path)):
                q, value = path[i].first
                if len(prefix) > 1:
                    value = self.join(prefix[-1][1], value)
                prefix.append((q, value))
            lap = prefix.pop()[1]
            wheel = prefix, [lap], {}
            step.route = 0, self.unit, wheel

        # Every state stores exactly the approach to the selected origin.
        route = step.route
        for current in reversed(path):
            if current.route is None:
                d, tail, wheel = route
                value = current.first[1]
                current.route = d + 1, self.join(value, tail) if d else value, wheel
            route = current.route

    def _ride(self, route, count):
        d, total, (prefix, powers, laps) = route
        turns, r = divmod(count - d, len(prefix))
        end, rest = prefix[r]
        join = self.join
        if turns:
            if turns in laps:
                value = laps[turns]
            else:
                k = turns.bit_length() - 1
                while len(powers) <= k:
                    powers.append(join(powers[-1], powers[-1]))
                value = powers[k]
                left = turns - (1 << k)
                while left:
                    k = left.bit_length() - 1
                    value = join(value, powers[k])
                    left -= 1 << k
                if len(laps) == 8:
                    laps.clear()
                laps[turns] = value
            total = join(total, value) if d else value
        elif not d:
            return prefix[r]
        if r:
            total = join(total, rest)
        return end, total

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.unit
        if self.rows > self.limit:
            self.runs.clear()
            self.rows = 0
        rows = self.runs.get(index)
        if rows is None:
            rows = self.runs[index] = {}
        step = rows.get(state) or self._step(rows, index, state)
        if count == 1:
            return step.first
        if step.answers is not None:
            answer = step.answers.get(count)
            if answer is not None:
                return answer

        if (count >= 16 and step.route is None
                and (count >= self.states or step.powers is None)):
            self._route(rows, index, state, step, count)
        if step.route is not None and count >= step.route[0]:
            answer = self._ride(step.route, count)
        else:
            k = count.bit_length() - 1
            answer = self._power(rows, index, step, k)
            left = count - (1 << k)
            if not left:
                return answer
            state, total = answer
            while left:
                k = left.bit_length() - 1
                other = rows.get(state) or self._step(rows, index, state)
                state, value = self._power(rows, index, other, k)
                total = self.join(total, value)
                left -= 1 << k
            answer = state, total
        if step.answers is None:
            step.answers = {}
        elif len(step.answers) == 12:
            step.answers.clear()
        step.answers[count] = answer
        return answer
