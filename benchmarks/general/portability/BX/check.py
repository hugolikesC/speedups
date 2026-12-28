"""Independent SKU decoding and ordered scan of the entire price ledger."""

from workload import cases, project, special


def reference(rows, requests):
    answers = []
    for sku in requests:
        style, option = divmod(sku, 100)
        colour, size = divmod(option, 10)
        for i, row in enumerate(rows):
            if row[1:4] == (style, colour, size):
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def compare(rows, requests):
    expected = reference(rows, requests)
    result = special(rows, requests)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result


def validate(rows, requests):
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(x) is int and -(2**30) <= x < 2**30 for x in requests)
    assert len(set(requests)) > 1
    keys = set()
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 7
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        rev, style, colour, size, regular, selling, live = row
        assert rev == len(rows) - i and 1000 <= style <= 9999
        assert 1 <= colour <= 4 and 1 <= size <= 6
        assert 0 < selling <= regular and live in (0, 1)
        key = project(row)
        assert type(key) is int and key == int(f"{style}{colour}{size}")
        keys.add(key)
    assert len(keys) < len(rows)
    answer = compare(rows, requests)
    assert -1 in answer and any(i >= 0 for i in answer)
    return answer


def edges():
    # Held variants still supersede an older live price, even if the newer
    # price is higher. Colour, size and style must each distinguish variants.
    rows = (
        (256, 4821, 1, 2, 2000, 2000, 0),
        (255, 4821, 2, 1, 2000, 1800, 1),
        (254, 4822, 1, 2, 2000, 1400, 1),
        (253, 4821, 1, 2, 2000, 1600, 1),
    ) + tuple((r, 9001, 4, 6, 1000, 900, 1) for r in range(252, 0, -1))
    requests = (482112, 482121, 482212, 482112, 482111, 900146,
                482146, -1, 900126, 111111, 482121, 900146)
    assert validate(rows, requests) == (0, 1, 2, 0, -1, 4, -1, -1, -1, -1, 1, 4)
    assert compare(rows, tuple(range(610011, 610023))) == (-1,) * 12


def check():
    one, two = cases(1), cases(2)
    saved = []
    for seed, data in ((1, one), (2, two)):
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert one[name][0] != two[name][0] and one[name][1] != two[name][1]
            answer = validate(rows, requests)
            assert len(answer) == (24 if name == "ordinary" else 96)
            if name == "adverse":
                assert answer.count(-1) == 64
            assert compare(rows, requests[::-1]) == answer[::-1]
            saved.append((answer, reference(rows, requests)))
        assert data == cases(seed)
    edges()
    assert all(answer == expected for answer, expected in saved)


if __name__ == "__main__":
    check()
    print("ok")
