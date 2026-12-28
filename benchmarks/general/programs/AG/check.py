"""Differential and interface checks for the editable table benchmark."""

from random import Random

import trial


def validate(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for child in value:
            validate(child, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def verify(payload, expected=None):
    validate(payload)
    name, initial, views, edits = payload
    answer = trial.direct(payload)
    if expected is not None:
        assert answer == expected
    assert len(answer) == 1 + len(edits)
    assert all(len(row) == len(views) for row in answer)
    validate(answer)
    assert len(repr(payload)) < 2**20 and len(repr(answer)) < 2**20
    assert trial.strong(payload) == answer
    result = trial.optimized(payload)
    assert result == answer
    return result


def count(payload, expected, method):
    name, initial, views, edits = payload
    evaluate = trial._operation(name)
    calls = 0

    def counted(table, view):
        nonlocal calls
        calls += 1
        return evaluate(table, view)

    assert method(counted, list(initial), views, edits) == expected
    return calls


def small():
    verify(('basket', ((2, 20), (1, 50), (100, 0), (50, 1)),
            (((2, 3), (3, 1)), ((3, 2),), ()),
            ((2, (100, 1)), (1, (1, 0)), (0, (1, 100)))),
           ((265, 50, 0), (175, 50, 0), (350, 100, 0), (350, 100, 0)))
    verify(('height', (2, 0, 10, 20, 30), ((2, 2), (0, 0)),
            ((1, 8), (4, 2), (4, 2), (1, 0))),
           ((15, 0), (17, 8), (10, 8), (10, 8), (8, 0)))

    # Identical outputs can mask a change from reading slot 1 to reading 5.
    # Edit both old and new slots, then switch back with duplicate requests.
    x, y = (0, 1, 0, 1, 0), (1, 1, 0, 1, 1)
    verify(('keypad', (0, 0, 1, 1, 1, 0, 1, 0),
            (b'\x00\x01', b'\x02', b'', b'\x03', b'\x00\x01'),
            ((0, 1), (1, 1), (5, 1), (0, 0), (5, 0), (1, 0))),
           (x, x, x, y, y, y, x))
    verify(('keypad', (0,) * 4, (), ((1, 0),)), ((), ()))
    verify(('basket', (), ((),), ()), ((0,),))


def varied(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for width in (1, 2, 29, 30, 31, 63, 65, 131):
        cells = tuple(pick(7) for _ in range(28))
        views = tuple(bytes(pick(4) for _ in range(pick(14))) for _ in range(width))
        edits = tuple((pick(28), pick(7)) for _ in range(40))
        verify(('keypad', cells, views, edits))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    small()
    saved = []
    previous = None
    print('seed case changes direct forward reverse (view evaluations)')
    for seed in (1, 2):
        varied(seed)
        cases = trial.cases(seed)
        assert tuple(cases) == ('first', 'second', 'third', 'adverse')
        for key, payload in cases.items():
            if previous is not None:
                assert previous[key] != payload
            result = verify(payload)
            saved.append((result, trial.direct(payload)))
            _, initial, views, edits = payload
            table = list(initial)
            changed = 0
            for slot, value in edits:
                changed += table[slot] != value
                table[slot] = value
            print(seed, key, changed, len(views) * (changed + 1),
                  count(payload, result, trial._forward),
                  count(payload, result, trial._reverse))
        assert cases == trial.cases(seed)
        previous = cases
    assert all(a == b for a, b in saved)
    print('OK')


if __name__ == '__main__':
    main()
