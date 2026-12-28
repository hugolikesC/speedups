"""Run with the path of the reviewed trial.py as the sole argument."""

import importlib.util
import sys
from random import Random

from competitor import competitor


def reference(payload):
    kind, initial, edits = payload
    rows = list(initial)

    def score():
        if kind == 'jobs':
            suffix = result = 0
            for ready, duration in reversed(rows):
                suffix += duration
                result = max(result, suffix + ready)
            return result
        if kind == 'text':
            return max(len(s) for s in b''.join(rows).split(b'\n'))
        low, result = 1 << 32, 0
        for reading in reversed(rows):
            result = max(result, reading - low)
            low = min(low, reading)
        return result

    out = [score()]
    for i, value in edits:
        rows[i] = value
        out.append(score())
    return tuple(out)


def verify(target, payload):
    expected = reference(payload)
    for solve in (competitor, target.direct, target.strong, target.optimized):
        result = solve(payload)
        assert type(result) is tuple and len(result) == 1 + len(payload[2])
        assert all(type(item) is int for item in result)
        assert result == expected, (solve.__name__, payload[0])
    return expected


def extra(seed):
    rng = Random(seed)
    pieces = (b'', b'\n', b'\n\n', b'\nA', b'AB\n', b'\nB\nCD', b'x\nxx\nxxx',
              b'Q' * 23, b'\r\x00\xff')
    for kind in ('jobs', 'text', 'tank'):
        yield kind, (), ()
        for n in (1, 2, 7, 8, 9, 31, 32, 33, 64, 125, 215):
            def draw():
                if kind == 'jobs':
                    return rng.randrange(100), rng.randrange(12)
                if kind == 'text':
                    return rng.choice(pieces)
                return rng.choice((0, (1 << 32) - 1, rng.randrange(100)))
            initial = tuple(draw() for _ in range(n))
            edits = [(0, initial[0])]
            for _ in range(12):
                i = rng.choice((0, n - 1, rng.randrange(n)))
                value = draw()
                edits.extend(((i, value), (i, value), (i, draw())))
            yield kind, initial, tuple(edits)
    yield 'tank', tuple(range(300)), ((0, 1 << 31), (299, 0), (0, 0), (299, 299))
    yield 'text', (b'aa',) * 120, ((40, b'\n'), (60, b'\n\n'), (40, b''), (60, b'!'))
    yield 'jobs', ((1 << 90, 0),) * 67, ((66, (0, 1)), (1, (0, 0)), (1, (1 << 96, 5)))


def main(path):
    spec = importlib.util.spec_from_file_location('reviewed_trial', path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    total = 0
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for payload in (*jobs.values(), *extra(seed)):
            expected = verify(target, payload)
            saved.append((payload, expected, competitor(payload)))
            total += len(expected)
    for payload, expected, prior in reversed(saved):
        assert prior == competitor(payload) == expected
    print(len(saved), 'payloads and', total, 'answers per implementation verified')


if __name__ == '__main__':
    main(sys.argv[1])
