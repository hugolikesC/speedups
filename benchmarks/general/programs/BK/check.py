"""Run from any checkout with python3 -B check.py."""

from random import Random

import trial


def corners(code):
    sign = -1 if code >= 4 else 1
    return tuple((code + sign * i) % 4 for i in range(4))


def reference(payload):
    tag, initial, original, edits = payload
    data = list(original)
    answers = []
    for a, b, insert in ((0, 0, b''),) + edits:
        assert 0 <= a <= b <= len(data)
        data[a:b] = insert
        state = initial
        if tag == 'tile':
            perm = corners(initial)
        result = []
        for item in data:
            if tag == 'tile':
                perm = tuple(perm[i] for i in corners(item))
                state = perm[0] + 4 * ((perm[1] - perm[0]) % 4 == 3)
            elif tag == 'week':
                state = (state + item) % 7
            elif tag == 'duty':
                state ^= item
            else:
                assert tag == 'peak'
                if item > state:
                    state = item
            result.append(state)
        answers.append(bytes(result))
    return tuple(answers)


def exercise(payload):
    old = repr(payload)
    expected = reference(payload)
    held = []
    for method in (trial.optimized, trial.strong, trial.direct, trial.optimized):
        value = method(payload)
        assert type(value) is tuple and all(type(x) is bytes for x in value)
        assert value == expected and repr(payload) == old
        held.append(value)
    assert all(answer == expected for answer in held)
    return expected


def seams():
    # Starting from identity, these walks visit every possible suffix product.
    walks = (('week', bytes([1]) * 7),
             ('tile', bytes([0, 1, 1, 1, 4, 1, 1, 1])),
             ('duty', bytes([0] + [i ^ (i - 1) for i in range(1, 16)])),
             ('peak', bytes(range(16))))
    for tag, walk in walks:
        size = len(walk)
        assert set(reference((tag, 0, walk, ()))[0]) == set(range(size))
        edits = tuple((0, 1, bytes([s])) for a in range(size)
                      for b in range(size) for s in (a, b))
        exercise((tag, 0, b'\0' + walk, edits))
        exercise((tag, size - 1, b'', ()))
        exercise((tag, size - 1, b'', ((0, 0, walk), (1, 1, b''), (size, size, walk),
                                       (1, size + 1, walk[::-1]), (0, 2 * size, b''))))
    # These two tile operations do not commute.
    assert exercise(('tile', 0, b'\1\4', ((0, 2, b'\4\1'),))) == (b'\1\5', b'\4\7')
    # A single old byte would need two new labels. Rescanning is essential.
    assert exercise(('peak', 0, b'\5\1\4', ((0, 1, b'\2'),))) == (b'\5\5\5', b'\2\2\4')


def stress(seed):
    rng = Random(seed)
    for tag, limit, states in (('week', 256, 7), ('tile', 8, 8),
                               ('duty', 16, 16), ('peak', 16, 16)):
        n = 0
        edits = []
        for _ in range(160):
            a = rng.randrange(n + 1)
            b = rng.randrange(a, n + 1)
            insert = bytes(rng.randrange(limit) for _ in range(rng.randrange(12)))
            edits.append((a, b, insert))
            n += len(insert) - (b - a)
        exercise((tag, rng.randrange(states), b'', tuple(edits)))


def check_shape(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for y in x:
            check_shape(y, depth + 1)
    elif type(x) is str:
        assert x.isascii()
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert type(x) is bytes


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ('first', 'second', 'third', 'adverse')
        assert trial.cases(seed) == cases
        for name, payload in cases.items():
            if seed == 2:
                assert payload != first[name]
            answer = exercise(payload)
            for obj in (payload, answer):
                check_shape(obj)
                assert len(repr(obj)) < 2**20
            saved.append((trial.optimized(payload), answer))
        if seed == 1:
            first = cases
        stress(seed)
    seams()
    assert all(answer == expected for answer, expected in saved)
    print('All differential, order, interface and retained-answer checks passed.')


if __name__ == '__main__':
    main()
