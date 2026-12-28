"""Lazy functional graphs for runs of weighted state transitions."""

_BLOCK = 64
_ROW_LIMIT = 16384


def _index(rows, start, symbol, nexts, costs):
    """Trace an unknown path up to a known state or its first repeat."""
    path = []
    seen = {}
    v = start
    while rows[v] is None:
        if v in seen:
            cut = seen[v]
            cycle = path[cut:]
            del path[cut:]
            prefix = [0]
            for i, u in enumerate(cycle):
                rows[u] = (0, i, -prefix[-1], cycle, prefix, ())
                prefix.append(prefix[-1] + costs[u][symbol])
            break
        seen[v] = len(path)
        path.append(v)
        v = nexts[v][symbol]

    if not path:
        return

    # Inherit only the path from the cycle through v. A previous trace
    # may extend beyond v, even inside the same block.
    depth, shift, bias, cycle, prefix, old = rows[v]
    full, used = divmod(depth, _BLOCK)
    blocks = old[:full] if full else []
    block = old[full][:used] if used else []
    blocks.append(block)
    for u in reversed(path):
        if len(block) == _BLOCK:
            block = []
            blocks.append(block)
        block.append(u)
        depth += 1
        shift -= 1
        bias += costs[u][symbol]
        rows[u] = (depth, shift, bias, cycle, prefix, blocks)


class _Engine:
    def __init__(self, spec):
        self.nexts, self.costs = spec
        symbols = len(self.nexts[0])
        self.tables = [None] * symbols
        self.slots = [None] * min(symbols, _ROW_LIMIT // len(self.nexts))
        self.cursor = 0

    def _allocate(self, symbol):
        old = self.slots[self.cursor]
        if old is not None:
            self.tables[old] = None
        self.slots[self.cursor] = symbol
        self.cursor = (self.cursor + 1) % len(self.slots)
        self.tables[symbol] = rows = [None] * len(self.nexts)
        return rows

    def apply(self, request):
        state, runs = request
        total = 0
        nexts, costs, tables = self.nexts, self.costs, self.tables
        for symbol, count in runs:
            if not count:
                continue
            if count == 1:
                total += costs[state][symbol]
                state = nexts[state][symbol]
                continue

            rows = tables[symbol]
            if rows is None:
                rows = self._allocate(symbol)
            row = rows[state]
            if row is None:
                _index(rows, state, symbol, nexts, costs)
                row = rows[state]
            depth, shift, bias, cycle, prefix, blocks = row

            if count < depth:
                # Tail vertices are stored at their depth minus one.
                page, offset = divmod(depth - count - 1, _BLOCK)
                state = blocks[page][offset]
                total += bias - rows[state][2]
            else:
                turns, pos = divmod(count + shift, len(cycle))
                state = cycle[pos]
                total += bias + turns * prefix[-1] + prefix[pos]
        return state, total


def make(spec):
    return _Engine(spec)
