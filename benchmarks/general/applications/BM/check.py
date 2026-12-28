"""Differential checks of the dispatch board against stable full sorting."""

from random import Random

from workload import cases, special


BOUND = 10**12


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    assert type(initial) is tuple and type(batches) is tuple
    n, b = len(initial), len(batches)
    assert 256 <= n <= 8192 and 4 <= b <= 64
    assert type(k) is int and 1 <= k <= n
    assert all(type(s) is int and -BOUND <= s <= BOUND for s in initial)
    assert n*b <= 240000 and k*b <= 80000 and sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < n
            assert type(score) is int and -BOUND <= score <= BOUND


def compare(*payloads):
    boards = []
    saved = []
    for payload in payloads:
        validate(payload)
        initial, k, batches = payload
        boards.append((special(initial, k), list(initial), k, batches))
    for j in range(max(len(p[2]) for p in payloads)):
        for engine, scores, k, batches in boards:
            if j >= len(batches):
                continue
            batch = batches[j]
            for i, replacement in batch:
                scores[i] = replacement
            # Equal scores retain original ID order.
            full = sorted(range(len(scores)), key=lambda i: -scores[i])
            expected = tuple(full[:k])
            answer = engine.apply(batch)
            assert type(answer) is tuple and all(type(i) is int for i in answer)
            assert answer == expected, (j, k, expected[:5], answer[:5])
            saved.append((answer, expected))
    del boards, engine
    assert all(a == b for a, b in saved)


def edges():
    # Change the winner, add a tie, remove it, and cross zero in both directions.
    yield (0,) * 256, 1, (
        (), ((255, BOUND),), ((30, BOUND), (0, -1)), ((30, -BOUND),),
        ((255, -1),), ((0, 0),), (), ((0, 0),))
    # Promote enough orders to trim the reserve and then demote all of them.
    initial = tuple(1000 - i for i in range(512))
    promote = tuple(tuple((i, 1001) for i in range(j, j + 10))
                    for j in (300, 310, 320))
    yield initial, 8, ((),) + promote + (
        tuple((i, -BOUND) for i in range(300, 330)), (), ((0, 977), (24, 977)))
    # All IDs are visible, including zero and negative scores.
    yield (0,) * 257, 257, (
        tuple((i, i % 5 - 2) for i in reversed(range(257))), (),
        ((4, -BOUND), (5, BOUND)), ((5, 0),), ())
    yield (7,) * 8192, 8192, (
        (), ((8191, 8),), ((0, -1), (8191, 7)), tuple((i, 0) for i in range(8192)))


def varied(seed, k):
    rng = Random(seed)
    n = 383
    initial = tuple(rng.randrange(-6, 7) for _ in range(n))
    batches = []
    for _ in range(40):
        size = rng.choice((0, 1, 2, 8, 15, 50, n))
        ids = rng.sample(range(n), size)
        batches.append(tuple((i, rng.randrange(-6, 7)) for i in ids))
    return initial, k, tuple(batches)


def main():
    generated = []
    for seed in (1, 2):
        result = cases(seed)
        assert type(result) is dict and len(result) == 1 and result == cases(seed)
        name, = result
        assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in " -" for c in name)
        if generated:
            assert name == first and result[name] != generated[0]
        first = name
        generated.append(result[name])
        compare(varied(seed, 7), varied(seed, 112))
    compare(*generated)
    compare(*edges())
    print("Both seeds, interleaved boards, reserves, ties and score bounds passed.")


if __name__ == "__main__":
    main()
