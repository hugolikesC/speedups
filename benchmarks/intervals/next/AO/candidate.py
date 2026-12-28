"""Editable interval reductions and shared orbits for repeated items."""


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)


class _Cycle:
    __slots__ = ("states", "prefix", "powers", "laps", "fold")

    def __init__(self, states, steps, join, identity):
        self.states = states
        self.prefix = [identity]
        total = steps[states[0]][1]
        for j in range(1, len(states)):
            self.prefix.append(total)
            total = join(total, steps[states[j]][1])
        self.powers = [total]
        self.laps = 1
        self.fold = total

    def rounds(self, count, join):
        if count == self.laps:
            return self.fold
        powers = self.powers
        level = count.bit_length() - 1
        while len(powers) <= level:
            value = powers[-1]
            powers.append(join(value, value))
        total = powers[level]
        rest = count - (1 << level)
        while rest:
            level = rest.bit_length() - 1
            total = join(total, powers[level])
            rest -= 1 << level
        self.laps = count
        self.fold = total
        return total


class _Atom:
    """All cached transitions belong to one position and one item version."""

    __slots__ = ("index", "piece", "jumps", "routes", "recent")

    def __init__(self, index, item):
        self.index = index
        self.piece = (item,)
        self.jumps = [{}]
        self.routes = {}
        self.recent = {}

    def _jump(self, level, state, scan, join):
        column = self.jumps[level]
        found = column.get(state)
        if found is None:
            if level == 0:
                found = scan(self.piece, self.index, state)
            else:
                mid, a = self._jump(level - 1, state, scan, join)
                end, b = self._jump(level - 1, mid, scan, join)
                found = end, join(a, b)
            column[state] = found
        return found

    def _discover(self, start, scan, join, identity):
        # Stop on entering a known route or seeing a state twice.
        routes = self.routes
        steps = self.jumps[0]
        seen = {}
        path = []
        s = start
        while s not in routes and s not in seen:
            seen[s] = len(path)
            path.append(s)
            step = steps.get(s)
            if step is None:
                step = steps[s] = scan(self.piece, self.index, s)
            s = step[0]

        if s in routes:
            distance, lead, cycle = routes[s]
        else:
            cycle = _Cycle(path[seen[s]:], steps, join, identity)
            distance, lead = 0, identity

        # Every visited state gets a path to the SAME cycle origin. The
        # first occurrence of s in a newly found cycle is the origin.
        for v in reversed(path):
            if v == s:
                distance, lead = 0, identity
            else:
                value = steps[v][1]
                lead = join(value, lead) if distance else value
                distance += 1
            routes[v] = distance, lead, cycle
        return routes[start]

    def run(self, count, state, engine):
        if count == 1:
            steps = self.jumps[0]
            result = steps.get(state)
            if result is None:
                result = steps[state] = engine.scan(self.piece, self.index, state)
            return result
        key = count * engine.states + state
        memo = self.recent
        hit = memo.get(key)
        if hit is not None:
            return hit
        scan, join = engine.scan, engine.join
        route = self.routes.get(state)
        if count >= engine.states or (route is not None and count >= route[0]):
            if route is None:
                route = self._discover(state, scan, join, engine.identity)
            distance, lead, cycle = route
            left = count - distance
            laps, tail = divmod(left, len(cycle.states))
            if laps:
                value = cycle.rounds(laps, join)
                if tail:
                    value = join(value, cycle.prefix[tail])
            else:
                value = cycle.prefix[tail]
            if distance:
                value = join(lead, value)
            reply = cycle.states[tail], value
        else:
            # A short request need not explore a whole orbit.
            level = count.bit_length() - 1
            while len(self.jumps) <= level:
                self.jumps.append({})
            reply = self._jump(level, state, scan, join)
            rest = count - (1 << level)
            if rest:
                end, total = reply
                while rest:
                    level = rest.bit_length() - 1
                    end, value = self._jump(level, end, scan, join)
                    total = join(total, value)
                    rest -= 1 << level
                reply = end, total
        if len(memo) == 128:
            memo.clear()
        memo[key] = reply
        return reply


class _Engine:
    __slots__ = ("data", "n", "scan", "join", "identity", "width", "states",
                 "blocks", "leaves", "atoms", "capacity", "recent", "pending",
                 "starts", "ends", "values", "full", "full_state", "credit")

    def __init__(self, items, scan, join, identity, width, states):
        self.data = items
        self.n = len(items)
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (self.n + width - 1) // width
        self.leaves = 1 << max(0, self.blocks - 1).bit_length()
        self.capacity = max(4, min(256, 4096 // states))
        self.clear()

    def clear(self):
        self.atoms = {}
        self.recent = {}
        self.pending = 0
        self.credit = self.n // 4
        self.starts = self.ends = self.values = None
        self.full = None
        self.full_state = -1

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        atom = self.atoms.get(index)
        if atom is None:
            if len(self.atoms) == self.capacity:
                del self.atoms[next(iter(self.atoms))]
            atom = self.atoms[index] = _Atom(index, self.data[index])
        return atom.run(count, state, self)

    def replace(self, edits):
        if not edits:
            return
        data = self.data
        starts = self.starts
        changed = False
        previous = -1
        for pos, item in edits:
            if data[pos] is item:
                continue
            if type(data) is tuple:
                data = self.data = list(data)
            data[pos] = item
            changed = True
            if self.atoms:
                self.atoms.pop(pos, None)
            block = pos // self.width
            if block == previous:
                continue
            previous = block
            if starts is None:
                self.pending += 1
                continue
            node = self.leaves + block
            if starts[node] >= 0:
                self.pending += 1
                while starts[node] >= 0:
                    starts[node] = -1
                    self.values[node] = None
                    node >>= 1
        if changed:
            self.pending = min(self.pending, self.blocks)
            self.full_state = -1
            self.full = None
            self.recent.clear()

    def _fill(self, node, lo, span, state):
        # Integer slots survive edits. Only the incoming state is a validity
        # tag. Internal joins write their results directly into the arrays.
        starts, ends, values = self.starts, self.ends, self.values
        if span == self.width:
            end, value = self.scan(tuple(self.data[lo:lo + span]), lo, state)
        else:
            half = span >> 1
            child = node << 1
            if starts[child] != state:
                self._fill(child, lo, half, state)
            end, value = ends[child], values[child]
            mid = lo + half
            if mid < self.n:
                child += 1
                if starts[child] != end:
                    self._fill(child, mid, half, end)
                end = ends[child]
                value = self.join(value, values[child])
        ends[node] = end
        values[node] = value
        starts[node] = state

    def _range(self, lo, hi, state, whole):
        width = self.width
        if self.starts is None:
            size = self.leaves * 2
            self.starts = [-1] * size
            self.ends = [0] * size
            self.values = [None] * size
        if whole:
            if self.starts[1] != state:
                self._fill(1, 0, self.leaves * width, state)
            return self.ends[1], self.values[1]

        first = (lo + width - 1) // width
        stop = hi // width
        if hi == self.n:
            stop = self.blocks
        have = lo != first * width
        if have:
            state, total = self.scan(tuple(self.data[lo:first * width]), lo, state)
        while first < stop:
            level = (stop - first).bit_length() - 1
            if first:
                level = min(level, (first & -first).bit_length() - 1)
            node = (self.leaves + first) >> level
            if self.starts[node] != state:
                self._fill(node, first * width, width << level, state)
            state = self.ends[node]
            value = self.values[node]
            total = self.join(total, value) if have else value
            have = True
            first += 1 << level
        last = stop * width
        if last < hi:
            state, value = self.scan(tuple(self.data[last:hi]), last, state)
            total = self.join(total, value)
        return state, total

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        whole = lo == 0 and hi == self.n
        if whole and self.full_state == state:
            return self.full
        remember = not whole or self.states != 1
        if remember:
            key = (lo * (self.n + 1) + hi) * self.states + state
            got = self.recent.get(key)
            if got is not None:
                return got
        direct = hi - lo < 2 * self.width
        if whole and 2 * self.pending >= self.blocks:
            # Don't keep rebuilding the tree between dense writes.
            self.starts = self.ends = self.values = None
            direct = True
        elif not direct and self.starts is None and self.credit > 0:
            # A few narrow requests on a large tuple need no flat index.
            self.credit -= hi - lo
            direct = self.credit > 0
        if direct:
            piece = self.data if whole else self.data[lo:hi]
            answer = self.scan(tuple(piece), lo, state)
        else:
            answer = self._range(lo, hi, state, whole)
        if whole:
            self.full_state = state
            self.full = answer
            self.pending = 0
        if remember:
            if len(self.recent) == 512:
                self.recent.clear()
            self.recent[key] = answer
        return answer
