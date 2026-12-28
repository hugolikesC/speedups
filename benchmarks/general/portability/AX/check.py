"""Differential and manufacturing log checks. Run with python3 -B check.py."""

from workload import cases, project, special


def reference(rows, requests):
    result = []
    for wanted in requests:
        order, step = divmod(wanted, 100)
        for i, row in enumerate(rows):
            if row[0] == order and row[1] == step:
                result.append(i)
                break
        else:
            result.append(-1)
    return tuple(result)


def check(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(w) is int for w in requests) and len(set(requests)) > 1
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        key = project(row)
        assert type(key) is int and divmod(key, 100) == row[:2]
    assert len({row[:2] for row in rows}) < len(rows)
    expected = reference(rows, requests)
    assert -1 in expected and max(expected) >= 0
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected
    assert special(rows, requests[::-1]) == expected[::-1]
    return actual, expected


def check_log(name, rows, requests):
    base = {}
    fixed = set()
    lengths = {}
    for row in rows:
        order, step, part, tote, qty, revision = row
        assert 100000 <= order <= 999999 and step in (10, 20, 30)
        assert 100 <= part < 140 and 1 <= qty <= 24
        ident = row[:4]
        if revision == 0:
            assert not fixed and ident not in base
            base[ident] = qty
            pair = order, step
            lengths[pair] = lengths.get(pair, 0) + 1
            assert tote == lengths[pair]
        else:
            assert revision == 1 and ident not in fixed
            assert abs(base[ident] - qty) == 1
            fixed.add(ident)
    assert len(fixed) == len(base) // 100 > 0
    minimum, maximum, divisor = (14, 22, 8) if name == "ordinary" else (1, 2, 2)
    assert all(minimum <= size <= maximum for size in lengths.values())
    missing = [divmod(k, 100) for k in requests if divmod(k, 100) not in lengths]
    assert len(missing) == len(requests) // divisor
    assert all((order, step - 10) in lengths for order, step in missing)


def edges():
    # Multiple steps per order, reprints after unrelated runs, endpoint IDs.
    rows = []
    for order in (1, 999999, 500012, 21, 17, 50, 644, 111):
        for step in (10, 20):
            for tote in range(1, 17):
                rows.append((order, step, 107, tote, 23, 0))
    rows.extend(((1, 10, 107, 1, 24, 1), (999999, 20, 107, 3, 22, 1)))
    requests = (99999920, 110, 120, -1, 110, 11120, 99999910, 0, 130, 1700, 120, 11110)
    result, _ = check(tuple(rows), requests)
    assert result == (48, 0, 16, -1, 0, 240, 32, -1, -1, -1, 16, 224)


def main():
    edges()
    previous = {}
    held = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            if previous:
                assert all(x != y for x, y in zip(pair, previous[name]))
            held.append(check(*pair))
            check_log(name, *pair)
        previous = data
    assert all(actual == expected for actual, expected in held)
    print("Manufacturing log checks passed")


if __name__ == "__main__":
    main()
