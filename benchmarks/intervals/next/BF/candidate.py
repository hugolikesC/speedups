"""Lazy interval summaries and anchored cycles of repeated actions."""


class _Sparse(dict):
    def __missing__(self, key):
        return None


def _digit(table, exponent, join):
    """A nonzero four-bit digit shifted to its position in the exponent."""
    if exponent not in table:
        low = exponent & -exponent
        table[exponent] = join(table[low], _digit(table, exponent - low, join))
    return table[exponent]


class _Cycle:
    __slots__ = "prefix", "digits", "high", "recent"

    def __init__(self, prefix, turn):
        self.prefix = prefix
        self.digits = {1: turn}
        self.high = 1
        self.recent = {}

    def power(self, count, join):
        # Only powers of one complete lap from this particular anchor.
        digits = self.digits
        if count in digits:
            return digits[count]
        recent = self.recent
        if count in recent:
            return recent[count]
        high = self.high
        while high * 2 <= count:
            value = digits[high]
            high *= 2
            digits[high] = join(value, value)
        self.high = high
        shift = (count.bit_length() - 1) & ~3
        part = (count >> shift) << shift
        result = _digit(digits, part, join)
        left = count - part
        if left:
            while left:
                shift = (left.bit_length() - 1) & ~3
                part = (left >> shift) << shift
                result = join(result, _digit(digits, part, join))
                left -= part
            if len(recent) >= 16:
                recent.clear()
            recent[count] = result
        return result


class _Action:
    __slots__ = "edges", "routes", "answers", "piece", "index"

    def __init__(self, index, item, states):
        self.index, self.piece = index, (item,)
        self.edges = [None] * states if states <= 256 else _Sparse()
        self.routes = [None] * states if states <= 256 else _Sparse()
        self.answers = {}

    def learn(self, start, count, scan, join, identity):
        # Follow only reachable transitions. A route stores the distance
        # and ordered contribution to the component's chosen cycle anchor.
        path, seen = [], {}
        state = start
        while len(path) < count:
            route = self.routes[state]
            if route is not None:
                break
            if state in seen:
                # First repeated state. Keep every proper prefix of a lap.
                prefix = [(state, identity)]
                pair = self.edges[state]
                for s in path[seen[state] + 1:]:
                    prefix.append(pair)
                    end, value = self.edges[s]
                    pair = end, join(pair[1], value)
                route = 0, identity, _Cycle(prefix, pair[1])
                self.routes[state] = route
                break
            seen[state] = len(path)
            path.append(state)
            edge = self.edges[state]
            if edge is None:
                edge = scan(self.piece, self.index, state)
                self.edges[state] = edge
            state = edge[0]
        else:
            return None

        # Build suffixes back to the anchor, then separately fold the
        # transient path leading into it. No subtraction or reordering.
        distance, lead, cycle = route
        for s in reversed(path):
            if s == state:
                distance, lead = 0, identity
                continue
            value = self.edges[s][1]
            lead = join(value, lead) if distance else value
            distance += 1
            self.routes[s] = distance, lead, cycle
        return self.routes[start]

    def answer(self, state, count, scan, join, identity):
        if count == 1:
            edge = self.edges[state]
            if edge is None:
                edge = self.edges[state] = scan(self.piece, self.index, state)
            return edge
        key = state, count
        previous = self.answers.get(key)
        if previous is not None:
            return previous
        route = self.routes[state]
        if route is None:
            route = self.learn(state, count, scan, join, identity)
        if route is None or count < route[0]:
            # The request ends on the way to the anchor.
            end, total = self.edges[state]
            for _ in range(1, count):
                end, part = self.edges[end]
                total = join(total, part)
        else:
            distance, lead, cycle = route
            laps, rest = divmod(count - distance, len(cycle.prefix))
            end, total = cycle.prefix[rest]
            if laps:
                turns = cycle.power(laps, join)
                total = join(turns, total) if rest else turns
            if distance:
                total = join(lead, total) if count > distance else lead
        if len(self.answers) >= 64:
            self.answers.clear()
        result = end, total
        self.answers[key] = result
        return result


class _Engine:
    def __init__(self, items, scan, join, identity, width, states):
        self.data, self.n, self.editable = items, len(items), False
        self.scan, self.join, self.identity = scan, join, identity
        self.width, self.states = width, states
        self.blocks = (self.n + width - 1) // width
        self.capacity = max(4, min(256, 8192 // states))
        self.clear()

    def clear(self):
        self.actions = {}
        self.layers = []
        self.exact = {}

    def repeat(self, index, count, state=0):
        if count == 0:
            return state, self.identity
        action = self.actions.get(index)
        if action is None:
            if len(self.actions) >= self.capacity:
                del self.actions[next(iter(self.actions))]
            action = self.actions[index] = _Action(index, self.data[index], self.states)
        return action.answer(state, count, self.scan, self.join, self.identity)

    def replace(self, edits):
        if not edits:
            return
        if not self.editable:
            self.data = list(self.data)
            self.editable = True
        changed = False
        for i, value in edits:
            if self.data[i] is value:
                continue
            changed = True
            self.data[i] = value
            self.actions.pop(i, None)
            block = i // self.width
            for layer in self.layers:
                if layer[block] is None:
                    break
                layer[block] = None
                block //= 2
        if changed:
            self.exact.clear()

    def _read(self, lo, hi, state):
        return self.scan(tuple(self.data[lo:hi]), lo, state)

    def _node(self, height, block, state):
        layer = self.layers[height]
        slot = layer[block]
        if slot is not None:
            if self.states == 1:
                return slot
            pair = slot.get(state)
            if pair is not None:
                return pair
        if height == 0:
            lo = block * self.width
            result = self._read(lo, lo + self.width, state)
        else:
            lower = height - 1
            left = 2 * block
            result = self._node(lower, left, state)
            if left + 1 < len(self.layers[lower]):
                end, right = self._node(lower, left + 1, result[0])
                result = end, self.join(result[1], right)
        if self.states == 1:
            layer[block] = result
        else:
            if slot is None or len(slot) >= 8:
                slot = layer[block] = {}
            slot[state] = result
        return result

    def _span(self, lo, hi, state):
        if not self.layers:
            size = self.blocks
            while size > 1:
                self.layers.append([None] * size)
                size = (size + 1) // 2
            self.layers.append([None])
        if lo == 0 and hi == self.n:
            return self._node(len(self.layers) - 1, 0, state)

        width = self.width
        start = (lo + width - 1) // width
        stop = self.blocks if hi == self.n else hi // width
        result = None
        if lo < start * width:
            result = self._read(lo, start * width, state)
            state = result[0]
        while start < stop:
            h = (stop - start).bit_length() - 1
            if start:
                h = min(h, (start & -start).bit_length() - 1)
            pair = self._node(h, start >> h, state)
            state = pair[0]
            result = pair if result is None else (state, self.join(result[1], pair[1]))
            start += 1 << h
        if stop * width < hi:
            state, value = self._read(stop * width, hi, state)
            result = state, self.join(result[1], value)
        return result

    def query(self, lo, hi, state=0):
        if lo == hi:
            return state, self.identity
        key = lo, hi, state
        result = self.exact.get(key)
        if result is None:
            if hi - lo < 2 * self.width:
                result = self._read(lo, hi, state)
            else:
                result = self._span(lo, hi, state)
            if len(self.exact) >= 128:
                self.exact.clear()
            self.exact[key] = result
        return result


def make(base, items, scan, join, identity, *, width=128, states=1):
    return _Engine(items, scan, join, identity, width, states)
