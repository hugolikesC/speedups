"""Check routing by recursion, direct indexing and enumeration of train pairs."""
from random import getstate

from workload import cases, special


def scalar(value):
    return value is None or (type(value) is int and 0 <= value <= 10**18)


def recursive(data, count, compute, requests):
    memo, depths = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(data)
        return data[i]

    def visit(q):
        assert type(q) is int and 0 <= q < count
        if q not in memo:
            children = []

            def ask(p):
                assert type(p) is int and 0 <= p < q
                children.append(p)
                return visit(p)

            value = compute(q, read, ask)
            assert scalar(value)
            memo[q] = value
            depths[q] = 1 + max((depths[p] for p in children), default=0)
            assert depths[q] <= 24
        return memo[q]

    page = tuple(visit(q) for q in requests)
    reached = len(memo)
    # Additional checks below never contribute to the demand count.
    full = tuple(visit(q) for q in range(count))
    del visit
    return page, reached, full


def pairs(data):
    # Exhaustively rank feasible pairs, without first discarding any feeder.
    arrival = [None if t is None else t + ride
               for t, ride in zip(data[:144], data[144:288])]
    feeders, connections, ends, spare = [], [], [], []
    for origin in range(6):
        for start in range(360, 461, 20):
            first = [i for i in range(origin * 12, origin * 12 + 12)
                     if data[i] is not None and data[i] >= start]
            pick = min(first, key=lambda i: (arrival[i], data[i], i), default=None)
            feeders.append(pick)
            for dest in range(6):
                walk = data[288 + 6 * origin + dest]
                options = []
                if walk is not None:
                    for i in first:
                        for j in range(72 + 12 * dest, 84 + 12 * dest):
                            if data[j] is not None and data[j] >= arrival[i] + walk:
                                options.append((arrival[j], arrival[i], data[i], i, data[j], j))
                if options:
                    finish, hub, _, feeder, dep, train = min(options)
                    assert feeder == pick
                    connections.append(train)
                    ends.append(finish)
                    spare.append(dep - hub - walk)
                else:
                    connections.append(None)
                    ends.append(None)
                    spare.append(None)
    return tuple(arrival + feeders + connections + ends + spare)


def call(engine, edits, requests):
    incoming = edits.copy()
    answer = engine.apply(incoming, requests)
    assert incoming == edits and type(answer) is tuple and len(answer) == len(requests)
    assert all(map(scalar, answer))
    incoming.clear()
    incoming[0] = None  # The caller can reuse this dictionary.
    return answer


def replay(sample):
    assert type(sample) is tuple and len(sample) == 4
    initial, count, compute, frames = sample
    assert type(initial) is tuple and len(initial) == 324
    assert type(count) is int and count == 828 and callable(compute)
    assert type(frames) is list and len(frames) == 90
    direct = special(initial, count, compute)
    # A second instance asks every question after every update, in reverse
    # order. It sees a different query history from the live pages.
    sweep = special(initial, count, compute)
    backwards = tuple(reversed(range(count)))
    data = list(initial)
    broad, retained = [], []
    demand = reached = empty = 0
    for step, frame in enumerate(frames):
        assert type(frame) is tuple and len(frame) == 2
        edits, queries = frame
        assert type(edits) is dict and type(queries) is tuple and len(queries) <= 200
        for i, value in edits.items():
            assert type(i) is int and 0 <= i < len(data)
            if step and step % 6 == 0:
                assert data[i] != value
            data[i] = value
        assert all(map(scalar, data)) and all(v is not None and v > 0 for v in data[144:288])
        if step and step % 6 == 0:
            assert len(edits) > len(data) // 2
            broad.append(len(edits))
        else:
            assert len(edits) <= 2
        expected, visits, full = recursive(data, count, compute, queries)
        assert full == pairs(data)
        actual = call(direct, edits, queries)
        assert actual == expected
        retained.append((actual, expected))
        for start in range(0, count, 180):
            page = backwards[start:start + 180]
            answer = call(sweep, edits if not start else {}, page)
            assert answer == tuple(full[q] for q in page)
        demand += len(queries)
        reached += visits
        empty += not queries
    assert all(x == y for x, y in retained)
    assert 2000 <= demand <= 20000 and reached <= 80000 and empty > 0
    print(demand, "requests,", reached, "distinct frame/question pairs,", empty, "empty pages")
    print(len(broad), "schedule refreshes changing", min(broad), "to", max(broad), "inputs")


def edges(compute):
    data = [None] * 144 + [10] * 144 + [2] * 36
    # Service 1 overtakes 0. Onward 73 and 74 tie. Train 75 is one minute early.
    for train, departure, duration in ((0, 360, 10), (1, 362, 5), (72, 369, 14),
                                       (73, 373, 6), (74, 373, 6), (75, 368, 1)):
        data[train], data[144 + train] = departure, duration
    engine = special(tuple(data), 828, compute)
    page = (144, 180, 396, 612, 180)
    cases_to_check = [
        ({}, (1, 73, 379, 4, 73)),
        ({73: None}, (1, 74, 379, 4, 74)),
        ({74: None}, (1, 72, 383, 0, 72)),
        ({217: 4}, ()),  # Change the running time of a cancelled service.
        ({73: 369}, (1, 73, 373, 0, 73)),
        ({288: None}, (1, None, None, None, None)),
        ({144: 5}, ()),  # Change the best feeder while the path is closed.
        ({288: 2}, (0, 75, 369, 1, 75)),
        ({145: 3}, (0, 75, 369, 1, 75)),  # Equal arrivals, earlier departure.
        ({0: 359}, (1, 75, 369, 1, 75)),
        ({1: None}, (None,) * 5),
    ]
    for edits, wanted in cases_to_check:
        for i, v in edits.items():
            data[i] = v
        queries = page if wanted else ()
        actual = call(engine, edits, queries)
        assert actual == wanted == recursive(data, 828, compute, queries)[0]

    # Seven then eight edits exercise both update paths at the last origin,
    # window and destination. A journey after midnight is still on this clock.
    night = (827, 611, 395, 179, 827)
    edits = {71: 1439, 215: 3, 143: 1442, 287: 7, 323: 0, 214: 5, 286: 2}
    assert call(engine, edits, ()) == ()
    assert call(engine, {}, night) == (0, 1449, 143, 71, 0)
    edits = {70: 1438, 214: 4, 142: 1442, 286: 2, 71: None, 143: None, 323: 0, 0: None}
    assert call(engine, edits, night) == (0, 1444, 142, 70, 0)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    state = getstate()
    samples = {seed: cases(seed) for seed in (1, 2)}
    for seed, by_name in samples.items():
        assert type(by_name) is dict and list(by_name) == ["morning-train-connections"]
        sample, = by_name.values()
        print("seed", seed)
        replay(sample)
        assert cases(seed) == by_name
    assert samples[1] != samples[2] and getstate() == state
    edges(sample[2])
    print("All recursive, specialist and train-pair checks passed.")


if __name__ == "__main__":
    main()
