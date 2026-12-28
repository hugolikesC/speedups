"""Differential and contract checks for the maintenance dispatch board."""

from workload import cases, special


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(v) is int and abs(v) <= 10**12 for v in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            room, value = pair
            assert type(room) is int and 0 <= room < n and room not in seen
            assert type(value) is int and abs(value) <= 10**12
            seen.add(room)


def exercise(*jobs):
    boards = []
    saved = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        boards.append((special(initial, k), list(initial), k, batches))
    for step in range(max(len(job[2]) for job in jobs)):
        for board, scores, k, batches in boards:
            if step >= len(batches):
                continue
            batch = batches[step]
            for i, value in batch:
                scores[i] = value
            expected = tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])
            result = board.apply(batch)
            assert type(result) is tuple and all(type(i) is int for i in result)
            assert result == expected, (step, result, expected)
            saved.append((result, expected))
    return saved


def edges():
    tied = (20,) * 256
    replace = tuple((i, 255 if i % 3 else 0) for i in reversed(range(256)))
    clear = tuple((i, 0) for i in range(256))
    updates = ((), ((255, 255), (10, 255)), ((10, 0),), replace, clear, (), ())
    for k in (1, 19, 256):
        yield tied, k, updates
    # First non-byte score midway through a batch, then further writes.
    yield tied, 3, (((8, 200), (2, -1), (6, 200)), (),
                    ((0, 10**12), (1, -10**12)), replace, ())
    yield tied, 4, ((), ((4, 256), (3, 256)), ((4, 0),), clear)
    signed = tuple((i % 7) - 4 for i in range(256))
    yield signed, 256, ((), ((255, 10**12), (0, -10**12)), replace, (), clear)
    large = (0,) * 8192
    yield large, 7, (((8191, 1), (1, 1)), (), ((1, 0),), ((8191, 0),))


def main():
    a, b = cases(1), cases(2)
    assert type(a) is type(b) is dict and len(a) == 1 and tuple(a) == tuple(b)
    name = next(iter(a))
    assert type(name) is str and 0 < len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in ' -' for c in name)
    assert a != b and cases(1) == a and cases(2) == b
    saved = exercise(a[name], b[name])
    for seed, payload in ((1, a[name]), (2, b[name])):
        initial, _, batches = payload
        full = sum(len(batch) == len(initial) for batch in batches)
        assert full == 4 and () in batches
        print(seed, len(initial), 'rooms,', len(batches), 'boards,',
              sum(map(len, batches)), 'replacements,', full, 'full reports')
    saved.extend(exercise(*edges()))
    for result, expected in saved:
        assert result == expected
    print(len(saved), 'ordered, retained boards verified')


if __name__ == '__main__':
    main()
