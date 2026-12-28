"""Staged binary lifting for runs of weighted state transitions."""


def make(spec):
    return _Engine(*spec)


class _Engine:
    __slots__ = ("_nexts", "_costs", "_tables", "_order", "_free")

    def __init__(self, nexts, costs):
        self._nexts = nexts
        self._costs = costs
        self._tables = [()] * len(nexts[0])
        self._order = []
        # One level holds a destination and a cost for each state.
        self._free = 524288 // len(nexts)

    def _extend(self, symbol, width):
        tables = self._tables
        levels = tables[symbol]
        if not levels:
            # Index by bit length, leaving index zero unused.
            levels = tables[symbol] = [None]
            self._order.append(symbol)

        needed = width + 1 - len(levels)
        while self._free < needed:
            victim = self._order.pop(0)
            if victim == symbol:
                self._order.append(victim)
                continue
            self._free += len(tables[victim]) - 1
            tables[victim] = ()
        self._free -= needed

        if len(levels) == 1:
            dest = [row[symbol] for row in self._nexts]
            gain = [row[symbol] for row in self._costs]
            levels.append((1, dest, gain))
        size, dest, gain = levels[-1]
        while len(levels) <= width:
            # Both halves must use the old destinations.
            gain = [a + gain[mid] for a, mid in zip(gain, dest)]
            dest = [dest[mid] for mid in dest]
            size *= 2
            levels.append((size, dest, gain))
        return levels

    def apply(self, request):
        state, runs = request
        total = 0
        tables = self._tables
        for symbol, count in runs:
            if count < 2:
                if count:
                    total += self._costs[state][symbol]
                    state = self._nexts[state][symbol]
                continue
            width = count.bit_length()
            levels = tables[symbol]
            if width >= len(levels):
                levels = self._extend(symbol, width)
            while width:
                size, dest, gain = levels[width]
                total += gain[state]
                state = dest[state]
                count -= size
                width = count.bit_length()
        return state, total
