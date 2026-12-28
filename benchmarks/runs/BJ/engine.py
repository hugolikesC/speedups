"""Weighted runs with a FIFO of exact results and a bounded orbit index."""

_RESULTS = 4096
_ORBIT_STATES = 16384
_DIRECT = 8


def make(spec):
    return _Engine(*spec)


class _Engine:
    def __init__(self, nexts, costs):
        self.nexts = nexts
        self.costs = costs
        self.results = {}
        self.fifo = []
        self.oldest = 0
        self.orbits = {}
        self.used = 0

    def apply(self, request):
        state, runs = request
        nexts, costs, results = self.nexts, self.costs, self.results
        total = 0
        for symbol, count in runs:
            if count == 0:
                continue
            if count == 1:
                total += costs[state][symbol]
                state = nexts[state][symbol]
                continue

            key = state, symbol, count
            result = results.get(key)
            if result is None:
                result = self._miss(state, symbol, count)
                if len(results) == _RESULTS:
                    i = self.oldest
                    del results[self.fifo[i]]
                    self.fifo[i] = key
                    self.oldest = (i + 1) % _RESULTS
                else:
                    self.fifo.append(key)
                results[key] = result
            state, delta = result
            total += delta
        return state, total

    def _miss(self, state, symbol, count):
        nexts, costs = self.nexts, self.costs
        if count <= _DIRECT:
            delta = 0
            for _ in range(count):
                delta += costs[state][symbol]
                state = nexts[state][symbol]
            return state, delta

        index = self.orbits.get(symbol)
        record = index.get(state) if index else None
        if record is None:
            # Insertion order is the walk order. Stop even on a partial orbit.
            first = {}
            prefix = [0]
            while state not in first:
                first[state] = len(first)
                prefix.append(prefix[-1] + costs[state][symbol])
                state = nexts[state][symbol]
                if len(first) == count:
                    return state, prefix[-1]

            entry = first[state]
            nodes = tuple(first)
            # Charge the entire walk, even if some old index entries overlap.
            if self.used + len(nodes) > _ORBIT_STATES:
                self.orbits.clear()
                self.used = 0
                index = None
            if index is None:
                index = self.orbits[symbol] = {}
            for node, pos in first.items():
                index[node] = pos, nodes, prefix, entry
            self.used += len(nodes)
            offset = 0
        else:
            offset, nodes, prefix, entry = record

        end = offset + count
        if end < len(nodes):
            return nodes[end], prefix[end] - prefix[offset]
        turns, rem = divmod(end - entry, len(nodes) - entry)
        end = entry + rem
        delta = turns * (prefix[-1] - prefix[entry]) + prefix[end] - prefix[offset]
        return nodes[end], delta
