"""Check the audit against binary lifting, direct steps and faulty engines."""

from itertools import product

from audit import _oracle, exercise


class Powers:
    """Build only the per-symbol powers needed so far."""

    def __init__(self, spec):
        self.nexts, self.costs = spec
        self.tables = {}

    def apply(self, request):
        state, runs = request
        total = 0
        for b, count in runs:
            if b not in self.tables:
                self.tables[b] = [(tuple(row[b] for row in self.nexts),
                                   tuple(row[b] for row in self.costs))]
            levels = self.tables[b]
            for bit in range(count.bit_length()):
                if bit == len(levels):
                    dest, cost = levels[-1]
                    levels.append((tuple(dest[t] for t in dest),
                                   tuple(w + cost[t] for w, t in zip(cost, dest))))
                if count & (1 << bit):
                    dest, cost = levels[bit]
                    total += cost[state]
                    state = dest[state]
        return state, total


def _short_check():
    checks = 0
    for a, b, c, d in product((0, 1), repeat=4):
        nexts = ((a, b), (c, d))
        costs = ((-3, 7), (4, 0))
        spec = nexts, costs
        engine = Powers(spec)
        for start, x, y in product(range(2), range(6), range(6)):
            runs = ((0, x), (1, y), (0, 1))
            state, total = start, 0
            for symbol, count in runs:
                for _ in range(count):
                    total += costs[state][symbol]
                    state = nexts[state][symbol]
            request = start, runs
            expected = state, total
            if _oracle(spec, request) != expected or engine.apply(request) != expected:
                raise AssertionError((spec, request, expected))
            checks += 1
    return checks


class _WrongSource(Powers):
    def __init__(self, spec):
        nexts, costs = spec
        changed = tuple(tuple(costs[t][b] for b, t in enumerate(row)) for row in nexts)
        super().__init__((nexts, changed))


class _LowBits(Powers):
    def apply(self, request):
        start, runs = request
        return super().apply((start, tuple((b, n % (1 << 62)) for b, n in runs)))


class _Reversed(Powers):
    def apply(self, request):
        start, runs = request
        return super().apply((start, runs[::-1]))


class _Stale(Powers):
    def __init__(self, spec):
        super().__init__(spec)
        self.last_runs = None

    def apply(self, request):
        # This cache key omits the start state.
        if self.last_runs != request[1]:
            self.last_runs = request[1]
            self.reply = super().apply(request)
        return self.reply


def _shared_factory():
    current = None

    class Handle:
        def apply(self, request):
            return current.apply(request)

    def make(spec):
        nonlocal current
        current = Powers(spec)
        return Handle()

    return make


def _converted(convert):
    class Faulty(Powers):
        def apply(self, request):
            return convert(*super().apply(request))

    return Faulty


class _Pair(tuple):
    pass


class _Number(int):
    pass


def main():
    direct = _short_check()
    counts = exercise(Powers)
    if not counts["saved_checks"]:
        raise AssertionError("No saved replies checked")

    faults = {
        "arrival cost": _WrongSource,
        "bit 62 lost": _LowBits,
        "run order": _Reversed,
        "stale reply": _Stale,
        "shared spec": _shared_factory(),
        "list": _converted(lambda s, w: [s, w]),
        "extra field": _converted(lambda s, w: (s, w, 0)),
        "tuple subclass": _converted(lambda s, w: _Pair((s, w))),
        "boolean state": _converted(lambda s, w: (False if s == 0 else s, w)),
        "float total": _converted(lambda s, w: (s, 0.0 if w == 0 else w)),
        "int subclass": _converted(lambda s, w: (s, _Number(w))),
        "rounded total": _converted(lambda s, w: (s, int(float(w)))),
    }
    for name, make in faults.items():
        try:
            exercise(make)
        except AssertionError:
            continue
        raise AssertionError(f"Accepted faulty engine ({name})")
    print(f"Passed {direct} direct checks, rejected {len(faults)} faulty engines", counts)


if __name__ == "__main__":
    main()
