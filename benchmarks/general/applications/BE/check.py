"""Compare every dashboard response with a stable sort of all topic IDs."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def validate(payload):
    assert type(payload) is tuple
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(s) is int and abs(s) <= _LIMIT for s in initial)
    for batch in batches:
        assert type(batch) is tuple and len(dict(batch)) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, score = pair
            assert type(i) is int and 0 <= i < n
            assert type(score) is int and abs(score) <= _LIMIT


def interleave(payloads):
    live = []
    for payload in payloads:
        validate(payload)
        initial, k, batches = payload
        live.append((special(initial, k), list(initial), k, batches))
    saved = []
    for index in range(max(len(p[2]) for p in payloads)):
        for board, scores, k, batches in live:
            if index >= len(batches):
                continue
            batch = batches[index]
            for i, count in batch:
                scores[i] = count
            # Equal scores retain the ascending ID order of the input range.
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            expected = tuple(order[:k])
            answer = board.apply(batch)
            assert type(answer) is tuple and all(type(i) is int for i in answer)
            assert answer == expected
            saved.append((answer, expected))
    return saved


def check(*payloads):
    saved = interleave(payloads)
    assert all(answer == expected for answer, expected in saved)


def generated(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    label, = data
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
    assert all(c.isalnum() or c in ' -' for c in label)
    payload = data[label]
    initial, k, batches = payload
    scores = list(initial)
    opened = closed = 0
    for batch in batches:
        for i, score in batch:
            assert score >= 0
            opened += scores[i] == 0 and score > 0
            closed += scores[i] > 0 and score == 0
            scores[i] = score
    assert () in batches and opened and closed and min(initial) == 0
    print(seed, 'topics', len(initial), 'k', k, 'requests', len(batches),
          'pairs', sum(map(len, batches)), 'activated', opened, 'cleared', closed)
    return label, payload


def stress(seed):
    draw = Random(seed).random
    values = (-_LIMIT, -1, 0, 1, 2, 3, 5, _LIMIT)

    def score():
        return values[int(draw() * len(values))]

    initial = tuple(score() for _ in range(1024))
    batches = []
    for size in (0, 1, 16, 95, 256, 257, 1024) * 5:
        start = int(draw() * 1024)
        batches.append(tuple(((start + 277 * j) % 1024, score()) for j in range(size)))
    return initial, 37, tuple(batches)


def main():
    label, a = generated(1)
    other, b = generated(2)
    assert label == other and a != b
    check(a, b)
    check(stress(1), stress(2))

    tied = (3,) * 256
    demote = tuple((i, -_LIMIT) for i in range(10))
    promote = tuple((i, _LIMIT) for i in range(255, 225, -1))
    replace = tuple((i, 0) for i in reversed(range(256)))
    # Identical starts, independent edits, depletion and growth across a tie.
    check((tied, 9, ((), demote, promote, promote, replace, (), ((255, 1),))),
          (tied, 9, (promote, (), demote, ((0, _LIMIT), (255, -_LIMIT)), ())),
          ((0,) * 256, 1, (((255, 1),), ((255, 0),), (), demote, promote)))
    check(((-_LIMIT,) * 8192, 8192,
           ((), ((8191, _LIMIT),), ((0, _LIMIT),), (), ((8191, -_LIMIT),))))
    print('All ordered answers and retained results verified.')


if __name__ == '__main__':
    main()
