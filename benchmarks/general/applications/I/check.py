"""Check online shortlists against a fresh stable sort at every poll."""
from itertools import product
from random import Random
from re import fullmatch

from workload import cases, special


def _score(x):
    return type(x) is int and -(10**12) <= x <= 10**12


def _validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n, m = len(initial), len(batches)
    assert type(initial) is tuple and 256 <= n <= 8192 and all(map(_score, initial))
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= m <= 64
    assert n * m <= 240000 and k * m <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert _score(score)
            seen.add(i)


def _exercise(payload):
    _validate(payload)
    initial, k, batches = payload
    # Two live desks start alike but receive different sequences of decisions.
    desks = (special(initial, k), special(initial, k))
    assert desks[0] is not desks[1]
    states = (list(initial), list(initial))
    saved = []
    for turn, batch in enumerate(batches):
        opposite = tuple(reversed(batches[-turn - 1]))
        for desk, scores, edits in zip(desks, states, (batch, opposite)):
            for i, score in edits:
                scores[i] = score
            order = sorted(range(len(scores)), key=lambda i: -scores[i])
            expected = tuple(order[:k])
            actual = desk.apply(edits)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected, (turn, k, actual[:12], expected[:12])
            saved.append((actual, expected))
    assert all(reply == answer for reply, answer in saved)
    return len(saved)


def _check_shift(payload):
    initial, k, batches = payload
    assert (len(initial), k, len(batches)) == (2048, 12, 48)
    assert batches[0] == () and all(1 <= s <= 120 for s in initial)
    scores = list(initial)
    for batch in batches:
        assert len(batch) <= 4
        for i, new in batch:
            old = scores[i]
            if old > 90:
                assert new == 0
            else:
                # The order is still open and its age has not changed.
                assert old > 0 and 1 <= new <= 120 and (new - old) % 30 == 0
            scores[i] = new


def _other_cases():
    # Every transition among binary scores on three IDs, with zeros elsewhere.
    ids = (0, 2, 255)
    for before, after in product(product((0, 255), repeat=3), repeat=2):
        initial = [0] * 256
        for i, score in zip(ids, before):
            initial[i] = score
        edits = ((), tuple(zip(ids, after)), (), tuple(zip(ids, before)))
        for k in (1, 2):
            yield tuple(initial), k, edits

    # Ties crossing the boundary, depleted reserves, then a wide replacement.
    ties = (10,) * 256
    batches = (
        (), ((0, 10),), ((2, 11), (0, 9)), ((0, 10), (2, 10)),
        tuple((i, 0) for i in range(16)), (),
        tuple((i, 255) for i in range(255, 192, -1)),
        tuple((i, 0) for i in range(193, 256)),
        ((0, 10), (15, 10)), ((1, 9), (250, 256), (201, 10**12)),
        ((80, -(10**12)), (201, 0), (250, 0)), (),
    )
    for k in (1, 2, 7, 127, 128, 255, 256):
        yield ties, k, batches

    # A promotion breaks a tie on ID alone at the bottom of the reserve.
    # Later demotions bring that entry into view without a dense refresh.
    yield (0,) * 256, 2, (
        (), ((6, 1), (5, 1), (2, 1), (1, 1)), ((3, 1),),
        ((2, 0), (1, 0)), ((0, 1), (5, 0)), ((3, 0),), (),
    )

    # Exercise both sides of the density cutoff, including a complete refresh.
    for seed in (1, 2):
        rng = Random(seed)
        n = 257
        initial = tuple(rng.randrange(6) for _ in range(n))
        batches = []
        for size in (1, 2, 0, 64, 65, 3, n, 1, 5, 0, 31, 4) * 2:
            candidates = (0, 1, 2, 3, 255)
            if seed == 2 and len(batches) >= 4:
                candidates += (-1, 256, -(10**12), 10**12)
            batches.append(tuple((i, rng.choice(candidates))
                                 for i in rng.sample(range(n), size)))
        for k in (1, 9, 128, 129, n):
            yield initial, k, tuple(batches)

    n = 8192
    initial = (-(10**12),) * n
    for k in (1, n):
        yield initial, k, ((), ((n - 1, 10**12),), ((0, 10**12),),
                           ((0, -(10**12)), (n - 1, -(10**12))), ())


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    count = 0
    generated = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1
        (name, payload), = data.items()
        assert type(name) is str and fullmatch(r"[a-zA-Z0-9 -]{1,60}", name)
        count += _exercise(payload)
        _check_shift(payload)
        assert cases(seed) == data
        generated.append((name, payload))
        batches = payload[2]
        print(f"Seed {seed} produced {sum(map(len, batches))} decisions "
              f"and {batches.count(())} empty polls")
    assert generated[0][0] == generated[1][0]
    assert generated[0][1] != generated[1][1]
    for payload in _other_cases():
        count += _exercise(payload)
    print(f"Checked {count} ordered replies and their saved values")


if __name__ == "__main__":
    main()
