"""Differential checks for the four stream jobs and boundary cases."""

import trial


def shape(obj, depth=0):
    if type(obj) is tuple:
        assert depth < 12
        for item in obj:
            shape(item, depth + 1)
    elif type(obj) is int:
        assert obj.bit_length() <= 256
    elif type(obj) is str:
        assert obj.isascii()
    else:
        assert obj is None or type(obj) in (bytes, bool)


def reference(payload):
    tag, rules, events = payload
    out = []
    for _, value in events:
        if tag == 'codes':
            out.append(bool(set(value[1:-1].split(b'|')).intersection(rules)))
        elif tag == 'stations':
            out.append(any((cap | value) == cap for cap in rules))
        else:
            out.append(any(bin(value ^ pat).count('1') < 5 for pat in rules))
    return tuple(out)


def compare(payload, saved):
    shape(payload)
    before = repr(payload)
    assert len(before) < (1 << 20)
    truth = reference(payload)
    for method in (trial.optimized, trial.direct, trial.strong):
        answer = method(payload)
        assert type(answer) is tuple and all(type(v) is bool for v in answer)
        assert answer == truth
        assert repr(payload) == before
        saved.append((answer, truth))


def main():
    titles = trial.label()
    assert type(titles) is tuple and len(titles) == len(set(titles)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in titles)
    saved = []
    a, b = trial.cases(1), trial.cases(2)
    for seed, jobs in ((1, a), (2, b)):
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for key, job in jobs.items():
            assert a[key] != b[key]
            compare(job, saved)
        assert trial.cases(seed) == jobs

    four = sum(1 << p for p in (0, 13, 26, 39))
    five = four | (1 << 63)
    examples = (
        ('codes', (b'AB', b'YY', b'AB'),
         (b'|AB|', b'|CAB|ABX|', b'|A|B|', b'|YY|AB|', b'|X|YY|')),
        ('stations', (0, 3, 12, 1 << 255),
         (0, 1, 5, 12, 15, 1 << 255, (1 << 255) | 1)),
        ('marks', (0, (1 << 64) - 1, 0),
         (0, four, five, 1 << 63, (1 << 64) - 1, 63)),
    )
    for tag, rules, inputs in examples:
        compare((tag, rules, ()), saved)
        compare((tag, (), tuple((7, v) for v in inputs)), saved)
        # Vary first-use misses around the fallback threshold. Later events
        # invalidate a previously successful rule, then use it again.
        for unique in (1, 2, 47, 48, 49, 64):
            prefix = tuple((i, inputs[0]) for i in range(unique))
            tail = tuple((i % 3, inputs[i % len(inputs)]) for i in range(90))
            compare((tag, rules, prefix + tail), saved)
    for old, expected in saved:
        assert old == expected
    print(len(saved), 'ordered replies verified')


if __name__ == '__main__':
    main()
