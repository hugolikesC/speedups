"""Replay both streams against independent tables of all possible answers."""

from workload import cases


def parks(data):
    # Inspect the raw source records in priority order for each location.
    capacity = [data[128 + i] if data[i] else None for i in range(128)]
    primary, final = [], []
    for site, need in enumerate(data[256:]):
        sources = (site, 96 + site // 4, 120 + site // 12)
        choice = next((s for s in sources
                       if capacity[s] is not None and capacity[s] >= need), None)
        primary.append(None if choice == sources[2] else choice)
        final.append(choice)
    totals = [12 - final[i:i + 12].count(None) for i in range(0, 96, 12)]
    return capacity + primary + final + totals


def grants(data):
    # Forward search by EXACT spend. Extend each old plan only once per project.
    costs, results = [], []
    exact = {0: 0}
    for i in range(16):
        base = 4 + 6 * i
        active, cost, points, kit, small, reduced = data[base:base + 6]
        fixed = active and data[i // 4]
        portable = active and kit
        costs.extend((cost if fixed else None, small if portable else None))
        choices = [(0, 0)]
        if fixed:
            choices.append((cost, points))
        if portable:
            choices.append((small, reduced))
        updated = {}
        for spent, benefit in exact.items():
            for payment, gain in choices:
                new = spent + payment
                if new <= 48:
                    updated[new] = max(updated.get(new, 0), benefit + gain)
        exact = updated
        # Convert exact spend to best value at or below each possible budget.
        best = 0
        for budget in range(49):
            best = max(best, exact.get(budget, 0))
            results.append(best)
    return costs + results


def scalar(x):
    assert x is None or (type(x) is int and -(10**18) <= x <= 10**18)


class Frame:
    """Memoize only within a frame and retain all edges, including cache hits."""

    def __init__(self, data, count, compute):
        self.data = data
        self.count = count
        self.compute = compute
        self.values = {}
        self.inputs = set()
        self.children = {}
        self.depth = {}

    def read(self, i):
        assert type(i) is int and 0 <= i < len(self.data)
        self.inputs.add(i)
        return self.data[i]

    def get(self, q):
        assert type(q) is int and 0 <= q < self.count
        if q in self.values:
            return self.values[q]
        children = []

        def ask(p):
            assert type(p) is int and 0 <= p < q
            children.append(p)
            return self.get(p)

        result = self.compute(q, self.read, ask)
        scalar(result)
        self.children[q] = children
        self.depth[q] = 1 + max((self.depth[p] for p in children), default=0)
        assert self.depth[q] <= 24
        self.values[q] = result
        return result


def replay(sample, reference):
    assert type(sample) is tuple and len(sample) == 4
    initial, count, compute, frames = sample
    assert type(initial) is tuple and 60 <= len(initial) <= 800
    assert type(count) is int and 150 <= count <= 2000 and callable(compute)
    assert type(frames) is list and 60 <= len(frames) <= 160
    data = list(initial)
    for x in data:
        scalar(x)
    total = reached = deepest = 0
    answers = []
    for step, pair in enumerate(frames):
        assert type(pair) is tuple and len(pair) == 2
        edits, requests = pair
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 200
        for i, x in edits.items():
            assert type(i) is int and 0 <= i < len(data)
            scalar(x)
            data[i] = x

        expected = reference(data)
        assert len(expected) == count
        frame = Frame(data, count, compute)
        answers.append(tuple(map(frame.get, requests)))
        assert answers[-1] == tuple(expected[q] for q in requests)
        total += len(requests)
        reached += len(frame.values)
        deepest = max(deepest, max(frame.depth.values(), default=0))

        if reference is parks and step % 11 == 3:
            assert frame.inputs.isdisjoint(edits)  # Offline canopy's forecast.
        if reference is parks and step % 11 == 9:
            site = requests[-1] - 224
            assert frame.children[128 + site] == [site]
            assert frame.children[224 + site] == [128 + site]
        if reference is grants and step % 4 in (1, 2):
            group = next(i for i in range(4) if not data[i])
            for i in range(4 * group, 4 * group + 4):
                assert 4 + 6 * i + 1 not in frame.inputs

        # Check even the questions outside the screen, after counting real demand.
        assert [frame.get(q) for q in range(count)] == expected
    assert 2000 <= total <= 20000
    if reference is parks:
        for i in range(0, len(frames), 11):
            site = frames[i][1][-1] - 224
            wind, cart = 96 + site // 4, 120 + site // 12
            assert answers[i] == answers[i + 10]
            assert answers[i + 2] == answers[i + 3]
            assert [a[-1] for a in answers[i + 1:i + 5]] == [site, wind, wind, None]
            assert answers[i + 5] == ()
            assert [a[-1] for a in answers[i + 6:i + 10]] == [cart, None, wind, site]
    return total, reached, deepest


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    refs = {"park-power-options": parks, "renewable-event-budget": grants}
    for seed in (1, 2):
        streams = cases(seed)
        assert type(streams) is dict and list(streams) == list(refs)
        for name, sample in streams.items():
            requests, pairs, depth = replay(sample, refs[name])
            assert depth == (4 if refs[name] is parks else 17)
            print(seed, name, requests, "requests,", pairs, "reached,", depth, "deep")


if __name__ == "__main__":
    main()
