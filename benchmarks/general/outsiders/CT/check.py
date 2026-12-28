"""Pass the path of the trial module as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import _runs, cases, label, special


def exhaustive(payload):
    # Keep every path for small inputs, even dominated choices and duplicates.
    _, rows, fees = payload
    paths = [[(0, 0)]]
    for row in rows:
        paths.append([(base + weight, k + 1)
                      for prev, weight in row for base, k in paths[prev]])
    return tuple(min((cost + k * f, k) for cost, k in paths[-1]) for f in fees)


def verify(trial, payload, tiny=False):
    kind, rows, fees = payload
    assert kind == 'route' and type(rows) is tuple and type(fees) is tuple
    assert all(type(f) is int and f >= 0 for f in fees)
    for end, row in enumerate(rows, 1):
        assert type(row) is tuple and row
        for edge in row:
            assert type(edge) is tuple and len(edge) == 2
            i, cost = edge
            assert type(i) is int and 0 <= i < end
            assert type(cost) is int and cost >= 0
    expected = exhaustive(payload) if tiny else None
    for method in (trial.direct, trial.strong, trial.optimized, special):
        got = method(payload)
        assert type(got) is tuple and len(got) == len(fees)
        assert all(type(p) is tuple and len(p) == 2 and
                   all(type(v) is int for v in p) for p in got)
        if expected is None:
            expected = got
        else:
            assert got == expected, (payload, method.__name__, expected, got)
    return expected


def edges(trial):
    assert _runs((0, 4)) == (((0, 0),), ((0, 8), (1, 0)))
    example = ('route', _runs((0, 4)), (8, 0, 9, 7, 8))
    assert verify(trial, example, True) == ((16, 1), (0, 2), (17, 1), (14, 2), (16, 1))

    for pixels in product((0, 1, 5), repeat=4):
        rows = _runs(pixels)
        for j, row in enumerate(rows, 1):
            for i, cost in row:
                # Directly evaluate every plausible representative gray level.
                assert cost == min(sum((x - c) ** 2 for x in pixels[i:j]) for c in range(6))
        verify(trial, ('route', rows, (12, 0, 1, 5, 3, 7, 5, 30)), True)

    # Sparse alternative counts, a genuine interior optimum and parallel edges.
    rows = (((0, 0),), ((1, 0),), ((0, 11), (1, 4), (2, 0), (1, 6)))
    for fees in ((), (0,), (5, 5, 5), (10, 4, 2, 7, 5, 3, 4), (9, 14, 1 << 65)):
        verify(trial, ('route', rows, fees), True)
    gap = (((0, 0),), ((1, 0),), ((0, 9), (2, 0)))
    verify(trial, ('route', gap, (6, 0, 2, 3, 4, 5, 7)), True)
    verify(trial, ('route', (), (1, 5, 0)), True)
    verify(trial, ('route', _runs((255,) * 7), (3, 0, 3, 1)), True)


def main(path):
    spec = spec_from_file_location('trial_under_test', path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)

    saved = []
    for seed in (1, 2):
        examples = cases(seed)
        assert type(examples) is dict and tuple(examples) == ('ordinary', 'adverse')
        assert cases(seed) == examples
        for name, payload in examples.items():
            assert type(payload) is tuple
            _, rows, fees = payload
            arcs = sum(map(len, rows))
            assert arcs * len(fees) < 100000
            result = verify(trial, payload)
            assert max(len(repr(payload)), len(repr(result))) < 1 << 20
            saved.append((payload, result, special(payload)))
            print(seed, name, 'pixels', len(rows), 'arcs', arcs, 'quotes', len(fees),
                  'distinct counts', len({k for _, k in result}))
    assert saved[0][0] != saved[2][0] and saved[1][0] != saved[3][0]
    edges(trial)
    for payload, expected, prior in reversed(saved):
        assert special(payload) == expected == prior
    print('Full answers, types, boundaries and repeated calls verified.')


if __name__ == '__main__':
    main(sys.argv[1])
