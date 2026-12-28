"""Compare each online answer with a fresh stable sort of all shelf IDs."""

from workload import cases, special


LIMIT = 10**12


def validate(payload):
    assert type(payload) is tuple
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(x) is int and -LIMIT <= x <= LIMIT for x in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, value = pair
            assert type(i) is int and 0 <= i < n
            assert type(value) is int and -LIMIT <= value <= LIMIT


def sample(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    name, = jobs
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    payload = jobs[name]
    validate(payload)
    initial, k, batches = payload
    sizes = tuple(map(len, batches))
    assert sizes.count(0) == 2 and sizes.count(len(initial)) == 5
    print("seed, shelves, k, requests, update pairs", seed, len(initial), k,
          len(batches), sum(sizes))
    return name, payload


def replay(*jobs):
    clients = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        clients.append((special(initial, k), list(initial), k, iter(batches)))
    saved = []
    for _ in range(max(len(job[2]) for job in jobs)):
        for client, scores, k, stream in clients:
            batch = next(stream, None)
            if batch is None:
                continue
            reply = client.apply(batch)
            for i, value in batch:
                scores[i] = value
            ids = sorted(range(len(scores)), key=lambda i: -scores[i])
            expected = tuple(ids[:k])
            assert type(reply) is tuple and all(type(i) is int for i in reply)
            assert reply == expected, (reply, expected)
            saved.append((reply, expected))
    return saved


def edge_jobs():
    flat = (0,) * 256
    reverse_full = tuple((i, i % 9) for i in reversed(range(256)))
    updates = ((), ((231, 255), (9, 255), (17, 255)), ((9, 0), (17, 0), (231, 0)),
               (), reverse_full, ((1, 255), (255, 255)), ())
    for k in (1, 64, 65, 256):
        yield flat, k, updates

    # Move out of byte range partway through a batch, then replace all scores.
    for outlier in (-1, 256, -LIMIT, LIMIT):
        yield flat, 12, (((40, 210), (35, outlier), (7, 210), (8, 255)),
                         (), ((35, 0), (7, -LIMIT), (150, LIMIT)),
                         reverse_full, ())
    yield (-LIMIT, 0, LIMIT, 0) * 64, 2, updates
    yield tuple(range(256)), 1, ((), ((0, -1), (1, LIMIT)), ((1, 0),), ())

    initial = tuple(i % 23 for i in range(8192))
    yield initial, len(initial), ((), ((8191, LIMIT), (4, -LIMIT)),
                                  tuple((i, 1) for i in reversed(range(8192))), ())


def main():
    name, a = sample(1)
    other, b = sample(2)
    assert name == other and a != b
    # Two independent clients start with the same shelves but receive different feeds.
    mirror = (a[0], a[1], a[2][::-1])
    saved = replay(a, b, mirror)
    saved.extend(replay(*edge_jobs()))
    assert all(reply == expected for reply, expected in saved)
    assert cases(1)[name] == a and cases(2)[name] == b
    print("Stable sorting, interleaving and saved replies passed", len(saved))


if __name__ == "__main__":
    main()
