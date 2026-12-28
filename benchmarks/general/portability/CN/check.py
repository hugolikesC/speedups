"""Check the first ticket for each preview against independent filter tests."""

from workload import cases, project, special


def filters(key):
    return key // 9, (key // 3) % 3, key % 3


def reference(rows, wanted):
    topic, channel, band = filters(wanted)
    for i, (group, medium, age, target) in enumerate(rows):
        if group != topic or medium != channel:
            continue
        if band == 0 and age >= target:
            return i
        if band == 1 and target - 10 <= age < target:
            return i
        if band == 2 and age < target - 10:
            return i
    return -1


def compare(rows, requests):
    expected = tuple(reference(rows, key) for key in requests)
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected
    return answer


def validate(rows, requests):
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120_000
    assert all(type(key) is int and 0 <= key < 72 for key in requests)
    assert len(set(requests)) > 1
    for a, b in zip(requests, requests[1:]):
        assert sum(x != y for x, y in zip(filters(a), filters(b))) == 1
    seen = set()
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 4
        assert all(type(v) is int and 0 <= v < 2**30 for v in row)
        topic, channel, age, target = row
        assert topic < 8 and channel < 3 and target > 0
        assert not i or age <= rows[i - 1][2]
        key = project(row)
        assert type(key) is int
        assert filters(key) == (topic, channel, int(age < target) + int(age < target - 10))
        seen.add(key)
    assert len(seen) < len(rows)
    answer = compare(rows, requests)
    assert -1 in answer and any(i >= 0 for i in answer)
    compare(rows, tuple(range(72)) + (71, 0, -1, 72, -(2**30), 2**30 - 1))
    assert compare(rows, requests[::-1]) == answer[::-1]
    return answer


def main():
    first, second = cases(1), cases(2)
    assert first == cases(1) and second == cases(2)
    saved = []
    for seed, data in ((1, first), (2, second)):
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            answer = validate(rows, requests)
            saved.append((rows, requests, answer))
            print(seed, name, len(rows), "rows", len(requests), "previews",
                  answer.count(-1), "misses")
    for name in first:
        assert first[name][0] != second[name][0]
        assert first[name][1] != second[name][1]

    # Exactly due, 10 minutes left, 11 minutes left and later duplicates.
    rows = ((1, 2, 60, 60), (3, 0, 55, 60), (1, 2, 50, 60),
            (1, 2, 49, 60), (1, 2, 20, 30), (1, 2, 15, 15))
    assert compare(rows, (17, 15, 16, 71, 15)) == (3, 0, 2, -1, 0)
    assert compare(((7, 2, 0, 15),) * 256, (71, 0, 71)) == (0, -1, 0)
    assert compare(((0, 0, 6, 5),) * 255 + ((0, 0, 5, 10),), (1, 0, 2)) == (255, 0, -1)
    for rows, requests, answer in saved:
        assert compare(rows, requests) == answer
    print("Queue preview checks passed.")


if __name__ == "__main__":
    main()
