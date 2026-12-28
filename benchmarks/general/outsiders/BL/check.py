"""Compare the cut-list specialist with a supplied rule evaluator."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import _SIZES, _catalog, cases, label, special


def validate(payload):
    assert type(payload) is tuple and len(repr(payload)) < 2 ** 20
    app, sizes, rules, batches = payload
    assert type(app) is str and app == 'paint'
    assert type(sizes) is tuple and type(batches) is tuple
    assert all(type(n) is int and 1 <= n <= 256 for n in sizes)

    def rule_list(items):
        assert type(items) is tuple
        for item in items:
            assert type(item) is tuple
            tests, action = item
            assert type(action) is tuple and len(action) == 2
            assert all(type(v) is int for v in action)
            assert type(tests) is tuple
            for pair in tests:
                assert type(pair) is tuple
                index, value = pair
                assert type(index) is int and 0 <= index < len(sizes)
                assert type(value) is int and 0 <= value < sizes[index]

    rule_list(rules)
    length = len(rules)
    for batch in batches:
        assert type(batch) is tuple
        start, remove, insert, records = batch
        assert type(start) is int and type(remove) is int
        assert 0 <= start <= start + remove <= length
        rule_list(insert)
        length += len(insert) - remove
        assert type(records) is tuple
        for record in records:
            assert type(record) is tuple
            fields, width = record
            assert type(fields) is bytes and len(fields) == len(sizes)
            assert all(x < n for x, n in zip(fields, sizes))
            assert type(width) is int


def exact(value, expected):
    assert type(value) is type(expected)
    if type(value) is tuple:
        assert len(value) == len(expected)
        for a, b in zip(value, expected):
            exact(a, b)
    else:
        assert type(value) is int and value == expected


def examples():
    rules, _ = _catalog(2)
    unit = (bytes((1, 2, 2, 2, 1, 1)), 700)
    yield ('paint', _SIZES, rules, ((0, 0, (), (unit,)),)), (
        ((11, 664), (11, 664), (21, 664), (21, 664), (31, 662), (31, 662),
         (56, 659), (57, 659), (58, 657), (60, 696), (70, 640)),)

    yield ('paint', (2,), (), ()), ()
    match = (((0, 1),), (7, -50))
    any_row = ((), (3, 0))
    repeated = (((0, 1), (0, 1)), (5, 1))
    impossible = (((0, 0), (0, 1)), (6, 1))
    record = (bytes((1,)), 20)
    changes = (
        (0, 0, (), (record,)),
        (1, 1, (repeated, impossible), ()),
        (0, 0, (any_row,), (record, (bytes((1,)), 60))),
        (0, 5, (), (record,)),
    )
    yield ('paint', (2,), (match, any_row, match), changes), (
        ((7, 1), (3, 20), (7, 1)),
        ((3, 20), (7, 1), (5, 21), (7, 1)),
        ((3, 60), (7, 10), (5, 61), (7, 10)), ())

    uniform = (((), (4, -1)),) * 33
    records = ((bytes((255, 1)), 10),)
    add = ((((1, 1), (0, 255)), (99, 2)),)
    yield ('paint', (256, 2), uniform, ((32, 0, add, records),)), (
        ((4, 9),) * 32 + ((99, 12), (4, 9)),)


def main(path):
    spec = spec_from_file_location('subject', path)
    subject = module_from_spec(spec)
    spec.loader.exec_module(subject)
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(x) is str and x.isascii() and len(x) <= 80 for x in descriptions)
    saved = []

    def compare(payload, known=None):
        validate(payload)
        before = repr(payload)
        expected = subject.direct(payload)
        if known is not None:
            exact(expected, known)
        assert len(repr(expected)) < 2 ** 20
        for fn in (special, subject.strong, subject.optimized):
            result = fn(payload)
            exact(result, expected)
            saved.append((result, expected))
        assert repr(payload) == before

    first = cases(1)
    for seed in (1, 2):
        inputs = cases(seed)
        assert type(inputs) is dict and tuple(inputs) == ('ordinary', 'adverse')
        assert inputs == cases(seed)
        for key, payload in inputs.items():
            if seed == 2:
                assert payload != first[key]
            compare(payload)
    for payload, known in examples():
        compare(payload, known)
    for result, expected in saved:
        exact(result, expected)
    print('ok: four generated jobs and four explicit examples')


if __name__ == '__main__':
    main(argv[1])
