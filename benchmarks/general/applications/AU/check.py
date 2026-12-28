"""Stable full-sort checks for the refill list."""

from workload import cases, special


def _require(ok):
    if not ok:
        raise AssertionError("ranking check failed")


def _score(v):
    return type(v) is int and -10**12 <= v <= 10**12


def _validate(payload):
    _require(type(payload) is tuple and len(payload) == 3)
    initial, k, batches = payload
    n = len(initial)
    _require(type(initial) is tuple and 256 <= n <= 8192 and all(map(_score, initial)))
    _require(type(k) is int and 1 <= k <= n)
    _require(type(batches) is tuple and 4 <= len(batches) <= 64)
    _require(n * len(batches) <= 240000 and k * len(batches) <= 80000)
    _require(sum(map(len, batches)) <= 60000 and () in batches)
    for batch in batches:
        _require(type(batch) is tuple)
        seen = set()
        for edit in batch:
            _require(type(edit) is tuple and len(edit) == 2)
            item, score = edit
            _require(type(item) is int and 0 <= item < n and item not in seen)
            _require(_score(score))
            seen.add(item)


def _verify(ids, expected):
    _require(type(ids) is tuple and ids == expected and all(type(i) is int for i in ids))


def _run(payload):
    _validate(payload)
    initial, k, batches = payload
    engines = (special(initial, k), special(initial, k))
    scores = [list(initial), list(initial)]
    saved = []
    # Feed identical initial specifications different streams, interleaved.
    for left, right in zip(batches, reversed(batches)):
        for obj, values, batch in zip(engines, scores, (left, right)):
            for item, score in batch:
                values[item] = score
            expected = tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])
            actual = obj.apply(batch)
            _verify(actual, expected)
            saved.append((actual, expected))
    for actual, expected in saved:
        _verify(actual, expected)
    return saved


def _edges():
    bound = 10**12
    initial = (0,) * 257
    batches = (
        (), ((256, -1), (255, -2)), ((256, -3), (255, -3)),
        ((256, bound), (0, -bound)), (), ((0, bound), (256, bound)),
        ((1, bound), (2, bound), (0, -bound), (256, -bound)),
        tuple((i, -bound) for i in reversed(range(257))),
        ((256, 1 - bound),), ((256, -bound),), (),
    )
    for k in (1, 31, 257):
        yield initial, k, batches

    # Formerly unranked changes matter when the leaders leave their groups.
    yield (50,) * 3 + (0,) * 253, 3, (
        (), ((7, 49),), ((7, 48), (12, 49)),
        ((2, -4), (0, -3)), ((7, 49),), ((1, 0), (12, 0)), (),
    )
    many = tuple(i - 4096 for i in range(8192))
    yield many, len(many), (
        ((8191, -bound), (0, bound)), (), tuple((i, 0) for i in range(8192)),
        tuple(enumerate(reversed(many))), ((4096, 0),), (),
    )


def check():
    jobs = []
    for seed in (1, 2):
        sample = cases(seed)
        _require(type(sample) is dict and len(sample) == 1 and sample == cases(seed))
        (name, payload), = sample.items()
        _require(type(name) is str and name.isascii() and 0 < len(name) <= 60)
        _require(all(c.isalnum() or c in " -" for c in name))
        jobs.append((name, payload))
        print(seed, len(payload[0]), "items,", len(payload[2]), "batches,",
              sum(map(len, payload[2])), "updates")
    _require(jobs[0][0] == jobs[1][0] and jobs[0][1] != jobs[1][1])
    count = 0
    for payload in (jobs[0][1], jobs[1][1], *_edges()):
        saved = _run(payload)
        for result, expected in saved:
            _verify(result, expected)
        count += len(saved)
    print("ok", count, "rankings and retained replies")


if __name__ == "__main__":
    check()
