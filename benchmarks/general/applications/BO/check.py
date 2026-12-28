"""Stable full-sort checks for the delivery review queue."""

from workload import cases, special


_LIMIT = 10**12


def validate(payload):
    if type(payload) is not tuple or len(payload) != 3:
        raise AssertionError('payload')
    initial, k, batches = payload
    n = len(initial)
    if (type(initial) is not tuple or not 256 <= n <= 8192
            or any(type(s) is not int or abs(s) > _LIMIT for s in initial)
            or type(k) is not int or not 1 <= k <= n):
        raise AssertionError('initial scores or capacity')
    if (type(batches) is not tuple or not 4 <= len(batches) <= 64
            or len(batches) * n > 240000 or len(batches) * k > 80000
            or sum(map(len, batches)) > 60000):
        raise AssertionError('job budget')
    for batch in batches:
        if type(batch) is not tuple:
            raise AssertionError('batch')
        seen = set()
        for item in batch:
            if type(item) is not tuple or len(item) != 2:
                raise AssertionError('assignment')
            i, s = item
            if (type(i) is not int or not 0 <= i < n or i in seen
                    or type(s) is not int or abs(s) > _LIMIT):
                raise AssertionError('ID or replacement score')
            seen.add(i)


def compare(answer, expected):
    if type(answer) is not tuple or any(type(i) is not int for i in answer) or answer != expected:
        raise AssertionError('incorrect IDs, order or types')


def run_pair(first, second):
    streams = []
    for payload in (first, second):
        validate(payload)
        initial, k, batches = payload
        streams.append((special(initial, k), list(initial), k, batches))
    saved = []
    for step in range(max(len(first[2]), len(second[2]))):
        for engine, scores, k, batches in streams:
            if step >= len(batches):
                continue
            batch = batches[step]
            for i, s in batch:
                scores[i] = s
            # Stable sort preserves increasing IDs on equal scores.
            expected = tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])
            reply = engine.apply(batch)
            compare(reply, expected)
            saved.append((reply, expected))
    del engine, streams
    for actual, expected in saved:
        compare(actual, expected)
    return len(saved)


def edge(n, k):
    initial = (-1,) * n
    batches = (
        (),
        ((n-1, -_LIMIT), (3, -1), (0, -_LIMIT)),
        ((7, _LIMIT), (4, 0), (n-1, _LIMIT), (1, _LIMIT)),
        ((1, -5), (7, -5), (n-1, 0), (0, 0)),
        tuple((i, i % 17 - 8) for i in reversed(range(n))),
        tuple((i, _LIMIT) for i in reversed(range(n))),
        (),
        ((0, -_LIMIT), (1, -_LIMIT)),
    )
    return initial, k, batches


def main():
    jobs = []
    label = None
    for seed in (1, 2):
        data = cases(seed)
        if type(data) is not dict or len(data) != 1 or data != cases(seed):
            raise AssertionError('generator')
        name, payload = next(iter(data.items()))
        if (type(name) is not str or not 1 <= len(name) <= 60 or not name.isascii()
                or any(not c.isalnum() and c not in ' -' for c in name)
                or label is not None and name != label):
            raise AssertionError('label')
        label = name
        validate(payload)
        initial, k, batches = payload
        scores = list(initial)
        changed = 0
        for batch in batches:
            for i, value in batch:
                changed += scores[i] != value
                scores[i] = value
        full = sum(len(b) == len(initial) for b in batches)
        if full < 3 or () not in batches:
            raise AssertionError('traffic mix')
        print(seed, 'rounds', len(initial), 'k', k, 'full', full,
              'updates', sum(map(len, batches)), 'changed', changed)
        jobs.append(payload)
    if jobs[0][0] == jobs[1][0] or jobs[0][2] == jobs[1][2]:
        raise AssertionError('seed variation')
    tested = run_pair(*jobs)
    tested += run_pair(edge(256, 1), edge(257, 3))
    tested += run_pair(edge(8192, 8192), edge(513, 259))
    print('Passed', tested, 'ordered top-k replies and saved reply checks')


if __name__ == '__main__':
    main()
