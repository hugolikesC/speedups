"""Validate generated catalogues and inspect literal short tours."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def inspect_data(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    links, charges, requests = data
    assert all(type(x) is tuple for x in data)
    assert len(links) == len(charges) == n and len(requests) == m
    incoming = {}
    for page, dest in enumerate(links):
        assert type(dest) is int and 0 <= dest < n
        value = charges[page]
        assert type(value) is int and 0 <= value <= 1000000
        if n > 1:
            assert page != dest and value > 0
        else:
            assert dest == page and value == 0
        # Every entry to the same product reuses the collection banner.
        # In a multi-collection tour every link to a cover crosses sections.
        assert incoming.setdefault(dest, value) == value
    if n == 2:
        # The sole cover has one thumbnail. Neither click changes banners.
        assert links == (1, 0)
        assert 85000 <= charges[0] <= 505000
        assert 64000 <= charges[1] <= 69000
    starts = []
    for query in requests:
        assert type(query) is tuple and len(query) == 2
        page, clicks = query
        assert type(page) is int and 0 <= page < n
        assert type(clicks) is int and horizon // 2 <= clicks <= horizon
        starts.append(page)
    assert not m or requests[0][1] == horizon
    return links, charges, tuple(starts)


def check_short(data):
    links, charges, requests = data
    assert all(k < 100 for _, k in requests)
    answers = direct(links, charges, requests)
    assert type(answers) is tuple and len(answers) == len(requests)
    for answer, (page, clicks) in zip(answers, requests):
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(x) is int for x in answer)
        path = [page]
        while len(path) <= clicks:
            path.append(links[path[-1]])
        expected = path[-1], sum(charges[source] for source in path[:-1])
        assert answer == expected, (page, clicks, answer, expected)


def hand_worked():
    # Two collections each have a cover and an item. Cover images use
    # 60000 and 120000 bytes, plus new banners of 20000 and 30000.
    # The two item images use 90000 and 125000 bytes.
    links = (1, 2, 3, 0)
    charges = (90000, 150000, 125000, 80000)
    requests = ((0, 0), (0, 2), (3, 1), (2, 3), (0, 5), (0, 2))
    expected = ((0, 0), (2, 240000), (0, 80000), (1, 295000), (1, 535000), (2, 240000))
    assert direct(links, charges, requests) == expected
    check_short((links, charges, requests))


def tiny_catalogues():
    for i in range(256):
        seed = 65537 * i - 719003
        n = 1 + (43 * i) % 113
        m = (17 * i + 3) % 25
        horizon = (11 * i) % 40
        data = generate(seed, n, m, horizon)
        assert data == generate(seed, n, m, horizon)
        original = inspect_data(data, n, m, horizon)
        check_short(data)
        longer = 2 * horizon + 1
        alternate = generate(seed, n, m, longer)
        assert original == inspect_data(alternate, n, m, longer)
        check_short(alternate)


def distant_horizon():
    # Generation only. Neither walker sees these requests.
    n, m, horizon = 1536, 192, 10**15
    data = generate(461, n, m, horizon)
    assert data == generate(461, n, m, horizon)
    signature = inspect_data(data, n, m, horizon)
    assert signature == inspect_data(generate(461, n, m, 0), n, m, 0)
    other = inspect_data(generate(462, n, m, horizon), n, m, horizon)
    assert all(a != b for a, b in zip(signature, other))
    links, charges, entries = signature
    assert len(set(links)) < n
    assert len(set(charges)) > 100 and len(set(entries)) > 30
    assert len({k for _, k in data[2]}) > 30
    empty = generate(463, n, 0, horizon)
    inspect_data(empty, n, 0, horizon)


if __name__ == "__main__":
    hand_worked()
    tiny_catalogues()
    distant_horizon()
