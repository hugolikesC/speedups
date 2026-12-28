"""Validate manifests and cross-check priority status against a unit ledger."""

from collections import Counter
from workload import PAGE_SIZE, cases, compute, special


class Indexed:
    def __init__(self, row):
        self.values = row

    def __getitem__(self, i):
        if type(i) is not int or not 0 <= i < 12:
            raise AssertionError('expected a valid scalar column')
        return self.values[i]

    def __iter__(self):
        raise AssertionError('row iteration')


def reference(row):
    ref, src, dst, qty, picked, sent, got, bad, due, today, closed, void = row
    # Partition all units outside usable stock, from destination to source.
    balances = (bad, sent - got, picked - sent, qty - picked)
    if void:
        return ref, src, dst, 0, 0, 0
    if closed:
        remainder = sum(balances)
        code = 7 if remainder else 6
        day = closed
    else:
        code, remainder = next(((4 - j, x) for j, x in enumerate(balances) if x), (5, 0))
        day = today
    return ref, src, dst, code, remainder, max(0, day - due)


def validate(row):
    if (type(row) is not tuple or len(row) != 12
            or any(type(x) is not int or not 0 <= x < 2**30 for x in row)):
        raise AssertionError(row)
    ref, src, dst, qty, picked, sent, got, bad, due, today, closed, void = row
    if not (min(ref, src, dst, due, today, qty) > 0 and src != dst
            and bad <= got <= sent <= picked <= qty and closed <= today
            and void in (0, 1) and not (void and (closed or sent))):
        raise AssertionError(row)


def compare(actual, expected):
    if (type(actual) is not tuple or len(actual) != len(expected) or actual != expected
            or any(type(line) is not tuple or any(type(x) is not int for x in line)
                   for line in actual)):
        raise AssertionError('wrong line, type or order')


def verify(rows, requests):
    if (type(rows) is not tuple or not 128 <= len(rows) <= 768
            or type(requests) is not tuple or requests):
        raise AssertionError('stream contract')
    for row in rows:
        validate(row)
    expected = tuple(map(reference, rows))
    compare(tuple(map(compute, rows)), expected)
    compare(tuple(compute(Indexed(row)) for row in rows), expected)
    answer = special(rows, requests)
    compare(answer, expected)
    compare(special(rows[::-1], ()), expected[::-1])
    compare(answer, expected)
    return Counter(line[3] for line in expected)


def edges():
    rows = []
    for qty in range(1, 6):
        for picked in range(qty + 1):
            for sent in range(picked + 1):
                for got in range(sent + 1):
                    for bad in range(got + 1):
                        for closed in (0, 20):
                            due = 19 + len(rows) % 4
                            rows.append((len(rows)+1, 2, 1, qty, picked, sent, got, bad,
                                         due, 21, closed, 0))
            rows.append((len(rows)+1, 2, 1, qty, picked, 0, 0, 0, 1, 21, 0, 1))
    limit = 2**30 - 1
    rows.extend(((limit, 1, 2, limit, limit, limit, limit, limit, 1, limit, limit, 0),
                 (limit-1, 1, 2, limit, 0, 0, 0, 0, limit, 1, 0, 0)))
    return tuple(rows)


def main():
    previous = {}
    for seed in (1, 2):
        manifests = cases(seed)
        if tuple(manifests) != ('ordinary', 'adverse') or manifests != cases(seed):
            raise AssertionError('case keys or repeatability')
        for name, pair in manifests.items():
            if type(pair) is not tuple or pair == previous.get(name):
                raise AssertionError('pair type or seed variation')
            rows, requests = pair
            if (len(rows) % PAGE_SIZE or len({r[0] for r in rows}) != len(rows)
                    or tuple(sorted(rows, key=lambda r: (r[2], r[8], r[0]))) != rows):
                raise AssertionError('pagination or manifest order')
            counts = verify(rows, requests)
            print(seed, name, len(rows), 'lines by status', tuple(counts[i] for i in range(8)))
        previous = manifests
    extra = edges()
    if set(verify(extra, ())) != set(range(8)):
        raise AssertionError('uncovered status')
    print('Passed', len(extra), 'additional lines across all eight statuses')


if __name__ == '__main__':
    main()
