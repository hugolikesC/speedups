"""Lazy weighted orbits for run-length encoded state transitions."""

_MAX_STATES = 16_384  # Counts all cached positions, including overlapping paths.


class _Orbit:
    __slots__ = ("states", "prefix", "seen", "period", "gain")

    def __init__(self, start):
        self.states = [start]
        self.prefix = [0]
        self.seen = {start: 0}
        self.period = 0

    def extend(self, end, symbol, nexts, costs, index):
        states, prefix, seen = self.states, self.prefix, self.seen
        state, total = states[-1], prefix[-1]
        while len(states) <= end:
            total += costs[state][symbol]
            state = nexts[state][symbol]
            first = seen.get(state)
            if first is not None:
                self.period = len(states) - first
                self.gain = total - prefix[first]
                self.seen = None
                return

            i = len(states)
            seen[state] = i
            states.append(state)
            prefix.append(total)
            # A merge with another path need not be a cycle in this one.
            index.setdefault(state, (self, i))


class _Engine:
    __slots__ = ("_spec", "_index", "_size")

    def __init__(self, spec):
        self._spec = spec
        self._index = [{} for _ in spec[0][0]]
        self._size = 0

    def apply(self, request):
        state, runs = request
        nexts, costs = self._spec
        total = 0
        for symbol, count in runs:
            if not count:
                continue
            if count == 1:
                total += costs[state][symbol]
                state = nexts[state][symbol]
                continue

            index = self._index[symbol]
            entry = index.get(state)
            if entry is None:
                path, offset = _Orbit(state), 0
                index[state] = path, offset
                self._size += 1
            else:
                path, offset = entry

            end = offset + count
            states = path.states
            if end >= len(states):
                if not path.period:
                    old = len(states)
                    path.extend(end, symbol, nexts, costs, index)
                    self._size += len(states) - old
                    if self._size >= _MAX_STATES:
                        self._index = [{} for _ in nexts[0]]
                        self._size = 0
                if path.period:
                    tail = len(states) - path.period
                    loops, remainder = divmod(end - tail, path.period)
                    total += loops * path.gain
                    end = tail + remainder

            total += path.prefix[end] - path.prefix[offset]
            state = states[end]
        return state, total


def make(spec):
    """Return an independent engine for a (nexts, costs) tuple."""
    return _Engine(spec)
