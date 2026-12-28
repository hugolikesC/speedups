"""Validate each reply with a fresh stable sort of all volume IDs."""

from workload import cases, special


LIMIT = 10**12


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def valid(payload):
    require(type(payload) is tuple and len(payload) == 3, "payload")
    initial, k, batches = payload
    n = len(initial)
    require(type(initial) is tuple and 256 <= n <= 8192, "score vector")
    require(all(type(v) is int and -LIMIT <= v <= LIMIT for v in initial), "scores")
    require(type(k) is int and 1 <= k <= n, "display size")
    require(type(batches) is tuple and 4 <= len(batches) <= 64, "batch count")
    require(n * len(batches) <= 240000 and k * len(batches) <= 80000, "size bounds")
    require(sum(map(len, batches)) <= 60000, "update budget")
    for batch in batches:
        require(type(batch) is tuple, "batch")
        used = set()
        for edit in batch:
            require(type(edit) is tuple and len(edit) == 2, "edit")
            i, value = edit
            require(type(i) is int and 0 <= i < n and i not in used, "ID")
            require(type(value) is int and -LIMIT <= value <= LIMIT, "score")
            used.add(i)


def exercise(payload):
    valid(payload)
    initial, k, batches = payload
    other_k = 1 if k > 1 else 7
    first = special(initial, k)
    second = special(initial[::-1], other_k)
    require(first is not second, "shared instance")
    current, other = list(initial), list(reversed(initial))
    saved = []

    def step(engine, scores, size, updates):
        for i, replacement in updates:
            scores[i] = replacement
        # Stable sorting preserves ascending ID order among equal scores.
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        expected = tuple(order[:size])
        result = engine.apply(updates)
        require(type(result) is tuple and all(type(i) is int for i in result), "types")
        require(result == expected, (len(saved), result[:20], expected[:20]))
        saved.append((result, expected))

    for forward, backward in zip(batches, reversed(batches)):
        step(first, current, k, forward)
        step(second, other, other_k, backward)
    require(all(got == want for got, want in saved), "changed earlier reply")


def edge_cases():
    # Ties just above and below the last visible ID. Include unchanged writes.
    yield tuple(20 if 40 <= i < 80 else 0 for i in range(256)), 5, (
        (), ((90, 20), (78, 9), (200, 4)), ((4, 20), (44, 10)),
        ((4, 19), (1, 20), (42, 21), (100, 20)), ((1, 20), (42, 21)),
        ((255, LIMIT), (4, -LIMIT), (0, LIMIT)), (),
    )
    # The ranking starts above zero, dips into zero and crosses it again.
    yield (5, 5, 3) + (0,) * 253, 3, (
        (), ((250, 1), (3, -3), (4, -6)), ((2, 0), (0, 0), (1, 0)),
        ((5, 1), (0, -1), (7, 0)), ((4, 0), (250, 0), (5, 0)), (),
        ((1, 1), (10, 3), (33, 4)), ((0, 2), (9, LIMIT)),
    )
    yield (-1,) * 256, 1, (
        ((200, 0),), ((10, 0),), ((200, -1), (10, -1)),
        ((0, -LIMIT), (1, -LIMIT)), (), ((50, 0),),
    )
    # A complete display, unordered bulk replacements and extreme scores.
    yield tuple(range(-128, 128)), 256, tuple(
        tuple((i, (LIMIT, 0, -LIMIT, -1, 1)[(i + tick) % 5]) for i in reversed(range(n)))
        for tick, n in enumerate((256, 63, 64, 65, 0, 255, 1))
    )
    yield (0,) * 8192, 8192, (
        (), ((8191, LIMIT), (0, -LIMIT)), ((8191, 0), (0, 0)), (),
    )


def main():
    runs = []
    for seed in (1, 2):
        data = cases(seed)
        require(type(data) is dict and len(data) == 1, "case count")
        name, payload = next(iter(data.items()))
        require(type(name) is str and name.isascii() and 1 <= len(name) <= 60
                and all(c.isalnum() or c in " -" for c in name), "case label")
        exercise(payload)
        require(data == cases(seed), "determinism or input mutation")
        require(() in payload[2] and max(map(len, payload[2])) <= 3, "traffic")
        runs.append((name, payload))
    require(runs[0][0] == runs[1][0] and runs[0][1] != runs[1][1], "seed contract")
    for payload in edge_cases():
        exercise(payload)
    print("PASS seeds 1 and 2, ties, empty and dense updates, two live queues and saved replies")


if __name__ == "__main__":
    main()
