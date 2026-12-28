"""Verify every dispatch list against stable full sorting."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def validate(payload):
    require(type(payload) is tuple and len(payload) == 3, "payload")
    initial, k, batches = payload
    n, count = len(initial), len(batches)
    require(type(initial) is tuple and 256 <= n <= 8192, "initial")
    require(all(type(v) is int and abs(v) <= _LIMIT for v in initial), "scores")
    require(type(k) is int and 1 <= k <= n, "k")
    require(type(batches) is tuple and 4 <= count <= 64, "batch count")
    require(n * count <= 240000 and k * count <= 80000, "output budget")
    require(sum(map(len, batches)) <= 60000, "update budget")
    for batch in batches:
        require(type(batch) is tuple, "batch")
        ids = set()
        for pair in batch:
            require(type(pair) is tuple and len(pair) == 2, "pair")
            i, value = pair
            require(type(i) is int and 0 <= i < n and i not in ids, "position")
            require(type(value) is int and abs(value) <= _LIMIT, "replacement")
            ids.add(i)


def compare(*payloads):
    # Keep all boards active together and alternate requests between them.
    boards = []
    saved = []
    for payload in payloads:
        validate(payload)
        initial, k, batches = payload
        boards.append((special(initial, k), list(initial), k, batches))
    for turn in range(max(len(batches) for _, _, _, batches in boards)):
        for board, scores, k, batches in boards:
            if turn >= len(batches):
                continue
            batch = batches[turn]
            for i, value in batch:
                scores[i] = value
            # IDs start in ascending order. Equal scores retain that order.
            want = tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])
            got = board.apply(batch)
            require(type(got) is tuple and all(type(i) is int for i in got), "reply types")
            require(got == want, (len(scores), k, turn, got[:10], want[:10]))
            saved.append((got, want))
    del board, boards
    require(all(got == want for got, want in saved), "old result changed")
    return len(saved)


def boundary_checks():
    tied = (0,) * 256
    promote = tuple((i, _LIMIT) for i in range(255, 205, -1))
    demote = tuple((i, -_LIMIT) for i, _ in promote)
    switch = ((), promote, (), demote, ((0, -_LIMIT),), ((255, 1), (0, 1)), ())
    count = compare((tied, 1, switch), (tied, 256, switch), (tied, 255, switch))

    # Drop more leaders than the reserve can cover, then recreate a cutoff tie.
    initial = tuple(512 - i for i in range(513))
    drop = tuple((i, -_LIMIT) for i in range(44))
    batches = ((), drop, ((512, 468), (2, 468)), ((2, 468),), (),
               tuple((i, 0) for i in range(512, -1, -1)), ())
    count += compare((initial, 32, batches), (initial, 513, batches))

    large = tuple(i % 3 - 1 for i in range(8192))
    dense = tuple((i, _LIMIT if i % 2 else -_LIMIT) for i in range(len(large)))
    trace = ((), dense, ((8191, -_LIMIT), (0, _LIMIT)), (), dense[::-1])
    count += compare((large, 8192, trace), (large, 11, trace))
    return count


def mixed(seed):
    rng = Random(seed)

    def draw(bound):
        return int(bound * rng.random())

    # Straddle the bulk update boundary with many ties and reversed input orders.
    n = 257
    initial = tuple(draw(11) - 5 for _ in range(n))
    batches = []
    for step in range(32):
        size = (0, 1, 8, 85, 86, 18, 210, 65)[step % 8]
        start = draw(n)
        stride = 1 + draw(n - 1)
        batches.append(tuple(((start + j * stride) % n, draw(13) - 6)
                             for j in range(size)))
    return compare(*((initial, k, tuple(batches)) for k in (1, 16, 32, 33, 129, 257)))


def main():
    samples = []
    for seed in (1, 2):
        got = cases(seed)
        require(type(got) is dict and len(got) == 1 and cases(seed) == got, "cases")
        ((name, payload),) = got.items()
        require(type(name) is str and 1 <= len(name) <= 60 and name.isascii()
                and all(c.isalnum() or c in " -" for c in name), "label")
        if samples:
            require(name == first_name and payload != samples[0], "seed variation")
        else:
            first_name = name
        samples.append(payload)
        initial, k, batches = payload
        require(any(not batch for batch in batches), "missing empty refresh")
        print(seed, len(initial), "orders,", k, "shown,", len(batches), "polls,",
              sum(map(len, batches)), "replacements")
    print(compare(*samples), "generated replies matched full sorting")
    print(boundary_checks() + mixed(1) + mixed(2), "additional replies matched")


if __name__ == "__main__":
    main()
