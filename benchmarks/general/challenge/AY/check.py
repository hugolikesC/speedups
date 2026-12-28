"""Usage: python3 -B check.py /path/to/trial.py"""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from competitor import competitor


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    else:
        assert type(actual) is int and actual == expected


def verify(target, job):
    expected = target.direct(job)
    for f in (target.strong, target.optimized, competitor):
        compare(f(job), expected)
    return expected


def counts(job, answers):
    tag, sources, queries = job
    maximum = {}
    for i, n in queries:
        maximum[i] = max(maximum.get(i, 0), n)
    original = sum(n for i, n in set(queries) if n < maximum[i])
    sliced = sum(n for i, n in queries if n < maximum[i])
    fields = sum(maximum.values())
    built = fields
    if tag == 'columns':
        patterns = {tuple(ch == 9 for ch in sources[i][:n]) for i, n in maximum.items()}
        built = sum(map(len, patterns))
    elif tag == 'inventory':
        replies = dict(zip(queries, answers))
        for i, n in maximum.items():
            old = sources[i][0]
            for end in range(7, n + 1, 7):
                stock = replies[i, n][end - 1]
                if stock == old:
                    built -= n - end
                    break
                old = stock
    return len(queries), len(set(queries)), fields, built, original, sliced


def extras():
    texts = (b'', b'\t\t\t', b'abc\tdef', b'xyz\txyz', b'abcdefgh\ti', b'abc def')
    yield 'columns', texts, ()
    yield 'columns', texts, tuple((i, n) for n in range(11)
                                  for i, s in enumerate(texts) if n <= len(s))
    plans = ((0, 0, (2, -4, 3, 0, 8, 0, -9)),
             (20, 20, (5, -10, 5, 5, 8, -2, -1)),
             (1, 999, (1, 2, 3, 4, 5, 6, 7)),
             (4, 14, (-12, -13, 9, 8, -4, 3, 1)),
             (99, 120, (0,) * 7))
    yield 'inventory', plans, tuple((i, n) for n in range(29) for i in (3, 1, 0, 4, 2))
    yield 'inventory', plans, ((2, 55), (0, 0), (3, 1001), (2, 56), (4, 57)) * 9
    lines = ((2, 2, 1), (7, -8, 10), (0, -1, 2), (-7, 32, 26),
             (10**50, -10**50, 16), (-3, 7, 20))
    yield 'line', lines, tuple((i, n) for i, (_, _, w) in enumerate(lines)
                               for n in range(w + 1, -1, -1))
    # Force the large-gather path, with empty and repeated full-length replies.
    for tag, src in (('columns', (b'\tq' * 128,)),
                     ('inventory', (plans[1],)), ('line', ((101, -27, 255),))):
        yield tag, src, ((0, 1), (0, 0), (0, 249), (0, 256), (0, 249)) * 21


def main(path):
    spec = spec_from_file_location('reviewed_trial', path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    print('seed case requests distinct max_total constructed original_slice direct_slice')
    for seed in (1, 2):
        cases = target.cases(seed)
        assert tuple(cases) == ('first', 'second', 'third', 'adverse')
        for name, job in cases.items():
            expected = verify(target, job)
            print(seed, name, *counts(job, expected))
            saved.append((job, expected, competitor(job)))
    for job in extras():
        verify(target, job)
    del target
    for job, expected, reply in reversed(saved):
        compare(reply, expected)
        compare(competitor(job), expected)
    print('Full values, types, order, edge cases and retained replies passed.')


if __name__ == '__main__':
    main(argv[1])
