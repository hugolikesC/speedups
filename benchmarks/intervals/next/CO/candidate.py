"""Demand-driven interval summaries for trusted pure scanners."""

from bisect import bisect_left


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.scan, self.join, self.empty = scan, join, identity
        self.width, self.states = width, states
        self.limit = max(8192, 8 * states)
        self.clear()

    def clear(self):
        self.last = self.answer = self.plan = None
        self.dirty = set()
        self._drop_ranges()
        self.paths = {}
        self.work = 0

    def _drop_ranges(self):
        self.results = {}
        self.bridges = {}
        self.ends = 0

    def _raw(self, lo, hi, state):
        data = self.data
        return self.scan(tuple(data if lo == 0 and hi == len(data) else data[lo:hi]),
                         lo, state)

    def replace(self, edits):
        if not edits:
            return
        if type(self.data) is tuple:
            self.data = list(self.data)
        data = self.data
        lo, hi = (0, 0) if self.last is None else self.last[:2]
        width = self.width
        changed = False
        for i, value in edits:
            if data[i] is value:
                continue
            data[i] = value
            changed = True
            if lo <= i < hi:
                self.dirty.add(i - (i - lo) % width)
            if self.paths:
                self.paths.pop(i, None)
        if changed and (self.results or self.bridges):
            self._drop_ranges()

    def _repair(self, lo, hi, state, node, dirty, depth):
        # A node is (input state, reply, split or None, left, right).
        if not dirty and node is not None and state == node[0]:
            return node
        w = self.width
        blocks = (hi - lo + w - 1) // w
        if not dirty or 4 * len(dirty) >= 3 * blocks:
            return state, self._raw(lo, hi, state), None, None, None

        if node is not None and node[2] is not None:
            cut, left, right = node[2:]
        else:
            # Isolate one hot block in two cuts. Deeper cuts stay balanced.
            if depth < 2 and len(dirty) == 1:
                cut = dirty[0] if dirty[0] > lo else lo + w
            else:
                cut = lo + (blocks // 2) * w
            left = right = None
        split = bisect_left(dirty, cut)
        left = self._repair(lo, cut, state, left, dirty[:split], depth + 1)
        right = self._repair(cut, hi, left[1][0], right, dirty[split:], depth + 1)
        answer = right[1][0], self.join(left[1][1], right[1][1])
        return state, answer, cut, left, right

    def _wing(self, mid, size, side, left):
        # Distances increase outwards. Extend the nearest contained summary.
        lengths, values = side
        i = bisect_left(lengths, size)
        if i < len(lengths) and lengths[i] == size:
            return values[i]
        old = lengths[i - 1] if i else 0
        # On a large inward miss, save a halfway point for further shrinking.
        halfway = i < len(lengths) and size - old > 2 * self.width
        stop = (size + old) // 2 if halfway else size
        while True:
            if left:
                value = self._raw(mid - stop, mid - old, 0)[1]
                if old:
                    value = self.join(value, values[i - 1])
            else:
                value = self._raw(mid + old, mid + stop, 0)[1]
                if old:
                    value = self.join(values[i - 1], value)
            lengths.insert(i, stop)
            values.insert(i, value)
            self.ends += 1
            if stop == size:
                break
            i, old, stop = i + 1, stop, size
        if len(lengths) > 512:
            del lengths[::2]
            del values[::2]
        return value

    def _fresh(self, lo, hi, state):
        if self.states != 1 or hi - lo < 2 * self.width:
            return self._raw(lo, hi, state)
        # Highest differing bit determines an interior boundary.
        shift = (lo ^ (hi - 1)).bit_length() - 1
        mid = ((hi - 1) >> shift) << shift
        if self.ends + len(self.bridges) >= 8192:
            self.bridges.clear()
            self.ends = 0
        if mid not in self.bridges:
            self.bridges[mid] = None
            return self._raw(lo, hi, 0)
        pair = self.bridges[mid]
        if pair is None:
            pair = self.bridges[mid] = (([], []), ([], []))
        a = self._wing(mid, mid - lo, pair[0], True)
        b = self._wing(mid, hi - mid, pair[1], False)
        return 0, self.join(a, b)

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.empty
        key = lo, hi, state
        if key == self.last:
            if self.dirty:
                self.plan = self._repair(lo, hi, state, self.plan, sorted(self.dirty), 0)
                self.dirty.clear()
                self.answer = self.plan[1]
            return self.answer

        result = self.results.get(key)
        if result is None:
            result = self._fresh(lo, hi, state)
            if len(self.results) >= 1024:
                self.results.clear()
            self.results[key] = result
        self.last, self.answer, self.plan = key, result, None
        self.dirty.clear()
        return result

    def repeat(self, index, count, state=0):
        if not count:
            return state, self.empty
        if self.work >= self.limit:
            self.paths.clear()
            self.work = 0
        bucket = self.paths.get(index)
        if bucket is None:
            bucket = self.paths[index] = ({}, {}, {}, {})
        steps, routes, exits, exact = bucket
        if count == 1:
            result = steps.get(state)
            if result is None:
                result = steps[state] = self.scan((self.data[index],), index, state)
                self.work += 1
            return result
        key = state, count
        result = exact.get(key)
        if result is not None:
            return result
        link = exits.get(state)
        if link is not None and count >= link[0]:
            result = self._laps(link, count)
        else:
            result = self._walk(index, count, state, steps, routes, exits)
        exact[key] = result
        self.work += 1
        return result

    def _walk(self, index, count, start, steps, routes, exits):
        # Grow only as far as demanded. A later start can enter an existing loop.
        if start not in routes:
            routes[start] = ([(start, self.empty)], {start: 0})
        prefix, seen = routes[start]
        join = self.join
        while len(prefix) <= count:
            state, acc = prefix[-1]
            step = steps.get(state)
            if step is None:
                step = steps[state] = self.scan((self.data[index],), index, state)
            q, value = step
            prefix.append((q, value if len(prefix) == 1 else join(acc, value)))
            self.work += 1
            if q not in exits:
                if q not in seen:
                    seen[q] = len(prefix) - 1
                    continue
                # Factor at the first repeated state. Rebuild a nonzero-offset
                # period in order because prefix subtraction is unavailable.
                cycle = prefix
                if seen[q]:
                    cycle = [(q, self.empty)]
                    for j in range(seen[q], len(prefix) - 1):
                        dest, value = steps[prefix[j][0]]
                        cycle.append((dest, join(cycle[-1][1], value)))
                exits[q] = 0, self.empty, (cycle, [cycle[-1][1]], {})
            if count - len(prefix) + 1 < exits[q][0]:
                continue
            # Each predecessor gets its own ordered path into the same cycle.
            for j in range(len(prefix) - 2, -1, -1):
                s = prefix[j][0]
                if s not in exits:
                    t, value = steps[s]
                    d, rest, loop = exits[t]
                    exits[s] = d + 1, join(value, rest) if d else value, loop
            return self._laps(exits[start], count)
        return prefix[count]

    def _laps(self, link, count):
        distance, total, loop = link
        cycle, powers, products = loop
        turns, tail = divmod(count - distance, len(cycle) - 1)
        join = self.join
        # Nearby counts and different starting states can share complete turns.
        if turns:
            if turns not in products:
                bit = turns.bit_length() - 1
                while len(powers) <= bit:
                    powers.append(join(powers[-1], powers[-1]))
                    self.work += 1
                value = powers[bit]
                rest = turns ^ (1 << bit)
                while rest:
                    bit = rest.bit_length() - 1
                    value = join(value, powers[bit])
                    rest ^= 1 << bit
                products[turns] = value
            total = join(total, products[turns]) if distance else products[turns]
        q, suffix = cycle[tail]
        return q, join(total, suffix) if tail else total
