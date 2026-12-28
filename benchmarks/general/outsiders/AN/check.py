"""Check against the target and independent enumeration of all interleavings."""

import importlib.util
from itertools import combinations
from random import Random
import sys

from workloads import cases, label, special


def routes():
    for left_steps in combinations(range(10), 5):
        at = 0
        indices = [at]
        for step in range(10):
            at += 6 if step in left_steps else 1
            indices.append(at)
        yield tuple(indices)


def compare(module, payload, paths):
    name, rows = payload
    assert type(payload) is tuple and type(name) is str and name == 'toll'
    assert type(rows) is tuple
    assert all(type(g) is bytes and len(g) == 36 for g in rows)
    assert len(repr(payload)) < 2**20
    expected = tuple(min(sum(map(g.__getitem__, p)) for p in paths) for g in rows)
    for method in (module.direct, module.strong, module.optimized, special):
        result = method(payload)
        assert type(result) is tuple and all(type(n) is int for n in result)
        assert result == expected, (method.__name__, payload, expected, result)
    return result, expected


def edges(seed):
    draw = Random(seed).random
    base = bytes(40 + int(120 * draw()) for _ in range(36))
    shifts = tuple(int(80 * draw()) - 40 for _ in range(11))
    shifted = bytes(v + shifts[i // 6 + i % 6] for i, v in enumerate(base))
    assert special(('toll', (shifted,)))[0] - special(('toll', (base,)))[0] == sum(shifts)
    extremes = (bytes(36), b'\xff' * 36, bytes([0, 255]) * 18,
                bytes([255, 0]) * 18, base, shifted, base[::-1], shifted, base)
    yield extremes
    # Each cell independently reaches both byte extremes.
    yield tuple(base[:i] + bytes([x]) + base[i+1:]
                for i in range(36) for x in (0, 255))
    yield tuple(bytes(int(256 * draw()) for _ in range(36)) for _ in range(24))


def main(path):
    spec = importlib.util.spec_from_file_location('tested_trial', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    paths = tuple(routes())
    assert len(set(paths)) == len(paths) == 252
    titles = label()
    assert type(titles) is tuple and len(titles) == 2
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in titles)
    previous, saved = None, [compare(module, ('toll', ()), paths)]
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        for name, payload in jobs.items():
            assert len(payload[1]) == 84
            assert previous is None or payload != previous[name]
            saved.append(compare(module, payload, paths))
            print(seed, name, len(payload[1]), 'grids checked')
        assert jobs == cases(seed)
        previous = jobs
        for rows in edges(seed):
            saved.append(compare(module, ('toll', rows), paths))
    assert all(answer == expected for answer, expected in saved)
    print('All interleaving, type, order and retained answer checks passed.')


if __name__ == '__main__':
    main(sys.argv[1])
