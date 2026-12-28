"""Deterministic interface, differential, branch and lifetime checks."""

from random import Random

from trial import cases, direct, label, optimized, strong


def valid(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            valid(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bytes, bool)


def compare(payload, expected=None):
    valid(payload)
    before = repr(payload)
    assert len(before) < 2 ** 20
    truth = direct(payload)
    if expected is not None:
        assert truth == expected
    assert len(truth) == len(payload[3]) + 1
    assert all(len(row) == len(payload[2]) for row in truth)
    assert len(repr(truth)) < 2 ** 20
    valid(truth)
    for run in (optimized, strong):
        answer = run(payload)
        valid(answer)
        assert answer == truth
        prefix = payload[:3] + (payload[3][:3],)
        assert run(prefix) == truth[:4]
        assert answer == truth and repr(payload) == before


def edges():
    for kind in ('quote', 'trip', 'pixel'):
        compare((kind, (), (), ()), ((),))
    cart = ((2, 3), (4, 1), (2, 1))
    compare(('quote', ((4, 5),), (cart, (), cart),
             ((4, 10), (2, 7), (2, None), (2, None), (2, 1))),
            ((None, 0, None), (None, 0, None), (38, 0, 38),
             (None, 0, None), (None, 0, None), (14, 0, 14)))
    compare(('pixel', ((2, (20, 255)),), ((2, 3), ()),
             ((3, (90, 255)), (2, None), (2, (200, 0)), (3, None))),
            (((20, 255), (0, 0)), ((20, 255), (0, 0)),
             ((90, 255), (0, 0)), ((90, 255), (0, 0)), ((0, 0), (0, 0))))

    # Repeated redirects force a full retrace. A quiet route must survive it.
    high = 1 << 140
    redirects = tuple((1, (20 + i, i)) for i in range(7))
    edits = redirects + ((high, (3, 5)), (26, (1, 2)), (1, (1, 6)))
    payload = ('trip', ((high, (4, 2)),), ((1, 3), (high, 2), (3, 0)), edits)
    compare(payload)
    result = optimized(payload)
    assert result[-3][1] == (3, 5)
    assert result[-2][0] == (26, 14)
    assert result[-1][0] == (1, 18)

    # Many bit positions, shared invalidations and a sparse edit after fallback.
    items = tuple(((1, 1), (i, 2)) for i in range(2, 135))
    changes = ((134, 8), (1, 5), (1, 2), (134, 3))
    compare(('quote', ((1, 1),), items, changes))


def main():
    names = label()
    assert len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and len(s) <= 80 for s in names)
    edges()
    prior = None
    for seed in (1, 2):
        all_cases = cases(seed)
        assert tuple(all_cases) == ('first', 'second', 'third', 'adverse')
        assert all_cases == cases(seed)
        rng = Random(seed)
        for name, payload in all_cases.items():
            if prior is not None:
                assert prior[name] != payload
            compare(payload)
            kind, data, jobs, changes = payload
            # Smaller panels with longer histories, deletions and ID reuse.
            for size in (1, 3, 7):
                panel = jobs[:size]
                pool = changes + data[:20]
                updates = []
                for _ in range(100):
                    key, value = pool[int(rng.random() * len(pool))]
                    updates.append((key, None if rng.random() < 0.25 else value))
                compare((kind, data, panel, tuple(updates)))
        prior = all_cases
    print('ok')


if __name__ == '__main__':
    main()
