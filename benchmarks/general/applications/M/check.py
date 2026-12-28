"""Check complete ordered rankings against stable full sorting."""

from itertools import product

from workload import cases, special


def validate(initial, k, batches):
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(v) is int and abs(v) <= 10**12 for v in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for edits in batches:
        assert type(edits) is tuple
        seen = set()
        for pair in edits:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(score) is int and abs(score) <= 10**12
            seen.add(i)


def compare(initial, k, batches):
    validate(initial, k, batches)
    first, second = special(initial, k), special(initial, k)
    assert first is not second
    left, right = list(initial), list(initial)
    saved = []
    for batch, other in zip(batches, reversed(batches)):
        for ranker, scores, edits in ((first, left, batch), (second, right, other[::-1])):
            for i, score in edits:
                scores[i] = score
            ordered = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            expected = tuple(ordered[:k])
            actual = ranker.apply(edits)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected, (k, actual[:10], expected[:10])
            saved.append((actual, expected))
    assert all(actual == expected for actual, expected in saved)


def generated(seed):
    job = cases(seed)
    assert type(job) is dict and len(job) == 1 and job == cases(seed)
    ((name, payload),) = job.items()
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    assert batches[0] == () and k == 3
    compare(initial, k, batches)
    print("seed", seed, "articles", len(initial), "edits per request", tuple(map(len, batches)))
    return name, payload


def ties():
    # Exercise every transition between the 27 assignments to three articles.
    # The remaining articles tie at zero and can replace a falling winner.
    ids = (250, 5, 0)
    words = tuple(product((-1, 0, 1), repeat=len(ids)))
    for start in words:
        scores = [0] * 256
        for i, v in zip(ids, start):
            scores[i] = v
        edits = [()]
        for end in words:
            changes = tuple((i, v) for i, v in zip(ids, end) if v != scores[i])
            edits.append(changes)
            edits.append(tuple((i, scores[i]) for i, _ in reversed(changes)))
        for k in (1, 2, 3, 4):
            compare(tuple(scores), k, tuple(edits))


def boundaries():
    low, high = -(10**12), 10**12
    for n in (256, 8192):
        initial = tuple(i % 7 - 3 for i in range(n))
        batches = (
            ((n - 1, high), (0, low), (7, high)),
            (),
            ((7, low), (6, low)),
            ((n - 1, low), (0, high), (1, high), (2, high)),
            tuple((i, low) for i in reversed(range(n))),
            ((n - 1, high), (1, low), (0, high)),
        )
        for k in (1, 3, n.bit_length(), n.bit_length() + 1, n - 1, n):
            compare(initial, k, batches)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    name, one = generated(1)
    other_name, two = generated(2)
    assert name == other_name and one != two
    ties()
    boundaries()
    print("Passed both jobs, tie transitions, limits, interleaved instances and retained replies.")
