"""Online, per-symbol selection between direct walks and weighted orbit jumps."""

_ROW_LIMIT = 32768


def _extend(rows, state, symbol, nexts, costs):
    """Index the unknown part of one forward orbit, including any new cycle."""
    tail = []
    while rows[state] is None:
        # A negative depth marks a temporary position on this walk.
        rows[state] = (-1, len(tail))
        tail.append(state)
        state = nexts[state][symbol]

    if rows[state][0] == -1:
        cut = rows[state][1]
        cycle = tail[cut:]
        del tail[cut:]
        prefix = []
        gain = 0
        for u in cycle:
            prefix.append(gain)
            gain += costs[u][symbol]
        for i, u in enumerate(cycle):
            rows[u] = (0, i, -prefix[i], cycle, prefix, len(cycle), gain, u)

    for u in reversed(tail):
        parent = nexts[u][symbol]
        depth, phase, bias, cycle, prefix, period, gain, a = rows[parent]
        # Combine two equal adjacent jumps and the new edge, or use one edge.
        b = rows[a][7]
        jump = b if depth - rows[a][0] == rows[a][0] - rows[b][0] else parent
        rows[u] = (depth + 1, phase - 1, costs[u][symbol] + bias,
                   cycle, prefix, period, gain, jump)


def _ancestor(rows, state, target, symbol, nexts):
    """Stop at the specified positive depth before the cycle."""
    while rows[state][0] > target:
        jump = rows[state][7]
        state = jump if rows[jump][0] >= target else nexts[state][symbol]
    return state


class _Engine:
    def __init__(self, spec):
        self.nexts, self.costs = spec
        size = len(self.nexts)
        symbols = len(self.nexts[0])
        self.remaining = [size] * symbols
        self.tables = [None] * symbols
        self.fifo = [None] * min(symbols, _ROW_LIMIT // size)
        self.slot = 0

    def _admit(self, symbol):
        size = len(self.nexts)
        old = self.fifo[self.slot]
        if old is not None:
            self.tables[old] = None
            self.remaining[old] = size
        self.fifo[self.slot] = symbol
        self.slot = (self.slot + 1) % len(self.fifo)
        rows = [None] * size
        self.tables[symbol] = rows
        return rows

    def apply(self, request):
        state, runs = request
        nexts, costs = self.nexts, self.costs
        tables, remaining = self.tables, self.remaining
        total = 0
        for symbol, count in runs:
            if count <= 2:
                if count:
                    total += costs[state][symbol]
                    state = nexts[state][symbol]
                    if count == 2:
                        total += costs[state][symbol]
                        state = nexts[state][symbol]
                continue

            rows = tables[symbol]
            if rows is None:
                # Each use contributes its steps beyond the direct fast path.
                if count - 2 < remaining[symbol]:
                    remaining[symbol] -= count - 2
                    for _ in range(count):
                        total += costs[state][symbol]
                        state = nexts[state][symbol]
                    continue
                rows = self._admit(symbol)

            if rows[state] is None:
                _extend(rows, state, symbol, nexts, costs)
            depth, phase, bias, cycle, prefix, period, gain, _ = rows[state]
            if count < depth:
                state = _ancestor(rows, state, depth - count, symbol, nexts)
                total += bias - rows[state][2]
            elif period == 1:
                total += bias + (count + phase) * gain
                state = cycle[0]
            else:
                turns, i = divmod(count + phase, period)
                total += bias + turns * gain + prefix[i]
                state = cycle[i]
        return state, total


def make(spec):
    return _Engine(spec)
