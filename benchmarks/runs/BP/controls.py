"""Exact direct and per-run cycle baselines for weighted transitions."""

# The entire generated stream has at most this many implied steps.
_DIRECT_LIMIT = 1_000_000


class Whole:
    """Walk every generated step. Bound the work for exceptionally long runs."""

    __slots__ = ("_nexts", "_costs")

    def __init__(self, spec):
        self._nexts, self._costs = spec

    def apply(self, request):
        state, runs = request
        nexts, costs = self._nexts, self._costs
        total = 0
        for symbol, count in runs:
            if count > _DIRECT_LIMIT:
                # After S steps the current state must lie on a cycle.
                size = len(nexts)
                for _ in range(size):
                    total += costs[state][symbol]
                    state = nexts[state][symbol]

                # Measure one turn, returning to the same state. Credit only
                # the number of whole turns in the remaining request.
                anchor = state
                period = gain = 0
                while True:
                    gain += costs[state][symbol]
                    state = nexts[state][symbol]
                    period += 1
                    if state == anchor:
                        break
                turns, count = divmod(count - size, period)
                total += turns * gain

            for _ in range(count):
                total += costs[state][symbol]
                state = nexts[state][symbol]
        return state, total


class Basic:
    """Find the first repeated state independently in each nonempty run."""

    __slots__ = ("_nexts", "_costs")

    def __init__(self, spec):
        self._nexts, self._costs = spec

    def apply(self, request):
        state, runs = request
        nexts, costs = self._nexts, self._costs
        total = 0
        for symbol, count in runs:
            if not count:
                continue
            seen = {}
            for step in range(count):
                previous = seen.get(state)
                if previous is not None:
                    first, before = previous
                    turns, tail = divmod(count - step, step - first)
                    total += turns * (total - before)
                    for _ in range(tail):
                        total += costs[state][symbol]
                        state = nexts[state][symbol]
                    break
                seen[state] = step, total
                total += costs[state][symbol]
                state = nexts[state][symbol]
        return state, total
