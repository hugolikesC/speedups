"""Check each update against a stable full sort from ascending photo IDs."""

from workload import cases, special


_LIMIT = 10 ** 12


def require(ok):
    if not ok:
        raise AssertionError("shortlist check failed")


def validate(payload):
    require(type(payload) is tuple and len(payload) == 3)
    initial, k, batches = payload
    n = len(initial)
    require(type(initial) is tuple and 256 <= n <= 8192)
    require(type(k) is int and 1 <= k <= n)
    require(all(type(v) is int and abs(v) <= _LIMIT for v in initial))
    require(type(batches) is tuple and 4 <= len(batches) <= 64)
    require(n * len(batches) <= 240000 and k * len(batches) <= 80000)
    require(sum(map(len, batches)) <= 60000)
    for batch in batches:
        require(type(batch) is tuple)
        seen = set()
        for pair in batch:
            require(type(pair) is tuple and len(pair) == 2)
            photo, score = pair
            require(type(photo) is int and 0 <= photo < n and photo not in seen)
            require(type(score) is int and abs(score) <= _LIMIT)
            seen.add(photo)


def step(engine, scores, k, edits, saved):
    answer = engine.apply(edits)
    for photo, replacement in edits:
        scores[photo] = replacement
    ordered = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    expected = tuple(ordered[:k])
    require(type(answer) is tuple and all(type(i) is int for i in answer))
    require(answer == expected)
    saved.append((answer, expected))


def replay(payload):
    validate(payload)
    initial, k, batches = payload
    other_k = k // 2 + 1
    first, second = special(initial, k), special(initial, other_k)
    a, b = list(initial), list(initial)
    saved = []
    for batch in batches:
        step(first, a, k, batch, saved)
        mirrored = tuple((len(b) - 1 - i, -v) for i, v in reversed(batch))
        step(second, b, other_k, mirrored, saved)
    del first, second
    require(all(answer == reference for answer, reference in saved))


def edges():
    ties = (0,) * 256
    edits = (
        (),
        ((255, 1), (0, -1), (10, 1), (4, 0)),
        ((0, 0), (10, 0), (255, 0)),
        tuple((i, i % 7) for i in reversed(range(128))),
        tuple((i, -_LIMIT) for i in reversed(range(129))),
        tuple((i, 0) for i in reversed(range(256))),
        ((255, _LIMIT), (1, -_LIMIT), (254, _LIMIT)),
        (),
    )
    for k in (1, 17, 256):
        yield ties, k, edits

    # Create and remove groups below the cutoff, then promote a tied member.
    yield (10, 10, 8, 8) + (-1,) * 252, 3, (
        (), ((255, -2),), ((255, -3),), (), ((3, 10),),
        ((255, 10), (0, -_LIMIT)), ((1, 10),), ((2, 10), (255, 8)), (),
    )

    # Initially distinct scores followed by one large tie and extreme scores.
    n = 8192
    yield tuple(range(n)), n, (
        ((0, _LIMIT), (n - 1, -_LIMIT)), (),
        tuple((i, -7) for i in range(n)),
        ((n - 2, _LIMIT), (n - 1, _LIMIT)), (),
    )


def main():
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        require(type(data) is dict and len(data) == 1 and data == cases(seed))
        name, payload = next(iter(data.items()))
        require(type(name) is str and 1 <= len(name) <= 60 and name.isascii())
        require(all(c.isalnum() or c in " -" for c in name))
        if previous is not None:
            require(name in previous and payload[0] != previous[name][0])
            require(payload[2] != previous[name][2])
        replay(payload)
        initial, k, batches = payload
        require(() in batches)
        require(data == cases(seed))
        print("Seed", seed, len(initial), "photos", k, "shown", len(batches),
              "batches", sum(map(len, batches)), "updates")
        previous = data

    for payload in edges():
        replay(payload)
    print("All stable-sort checks passed.")


if __name__ == "__main__":
    main()
