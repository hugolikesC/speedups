"""Exact output, independent examples and structural work checks."""

from itertools import product

import trial


def plain(obj, depth=0):
    assert depth <= 12
    if type(obj) is tuple:
        for item in obj:
            plain(item, depth + 1)
    elif type(obj) is int:
        assert obj.bit_length() <= 256
    elif type(obj) is str:
        assert obj.isascii()
    else:
        assert obj is None or type(obj) in (bool, bytes)


def oracle(payload):
    kind, data, spans = payload
    if kind == 'track':
        expected = tuple((b[0] - a[0], b[1] - a[1]) for a, b in zip(data, data[1:]))
    elif kind == 'html':
        entities = {'<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;', "'": '&#x27;'}
        expected = tuple(''.join(entities.get(c, c) for c in s) for s in data)
    else:
        expected = bytes((r * 77 + g * 150 + b * 29) // 256 for r, g, b in data)
    assert all(0 <= lo <= hi <= len(expected) for lo, hi in spans)
    return tuple(expected[lo:hi] for lo, hi in spans)


def compare(payload):
    expected = oracle(payload)
    replies = tuple(fn(payload) for fn in (trial.optimized, trial.strong, trial.direct))
    assert all(answer == expected for answer in replies)
    return replies, expected


def check_boundaries():
    spans = [(a, b) for a in range(4) for b in range(a, 4)]
    samples = (('track', ((0, 0), (1, 3), (5, 2), (5, 2))),
               ('html', ('', "&<>", "'\"")),
               ('rgb', ((0, 0, 0), (255, 255, 255), (233, 0, 78))))
    for tag, source in samples:
        for batch in product(spans, repeat=3):
            compare((tag, source, batch))
        compare((tag, source, ()))
        compare((tag, source, ((0, 3),)))
        long = ((1, 3), (0, 3), (2, 2), (0, 1)) * 131
        compare((tag, source, long))
    for tag, source in (('track', ((5, 8),)), ('rgb', ()), ('html', ())):
        compare((tag, source, ((0, 0), (0, 0))))
    # Misleading prefixes in both directions, including an overlap at a cut.
    source = tuple(str(i) for i in range(300))
    single = tuple((i, i + 1) for i in range(280))
    late = single[:8] + ((4, 120),) * 64
    early = ((0, 2), (1, 3)) + single[3:257] + ((255, 258),) * 3
    assert not trial._share(late) and trial._share(early)
    compare(('html', source, late))
    compare(('html', source, early))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for name, job in jobs.items():
            if previous:
                assert previous[name][1] != job[1] and previous[name][2] != job[2]
            replies, expected = compare(job)
            saved.append((replies, expected))
            for value in (job, *replies):
                plain(value)
                assert len(repr(value).encode('ascii')) < 2**20
            spans = job[2]
            requested = sum(b - a for a, b in spans)
            unique = len({i for a, b in spans for i in range(a, b)})
            print(seed, name, 'windows', len(spans), 'requested', requested,
                  'distinct', unique, 'merge', trial._share(spans))
        assert jobs == trial.cases(seed)
        previous = jobs
    check_boundaries()
    assert all(all(reply == expected for reply in replies) for replies, expected in saved)
    print("All differential and retained-output checks passed.")


if __name__ == '__main__':
    main()
