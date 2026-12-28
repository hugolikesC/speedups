"""Exact frame replay and independent route checks on the model layout."""

from workload import _TRACK, cases, label, post, score, special


def _int(value):
    assert type(value) is int and abs(value) < 2**63


def _size(value):
    assert len(repr(value).encode("ascii")) <= 1024 * 1024


def _encode(speed, closed, start, end):
    return speed * 4096 + closed * 256 + start * 16 + end


def _fresh(payload):
    initial, frames = payload
    assert type(payload) is tuple and type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    _size(payload)
    replies = []
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        results = []
        for item in items:
            _int(item)
            assert item // 4096 > 0 and item // 256 % 16 <= 14
            assert item // 16 % 16 < 13 and item % 16 < 13
            raw = score(item)
            answer = post(raw)
            _int(raw)
            _int(answer)
            assert answer == 1 + (raw - 1) // 500
            results.append(answer)
        replies.append(tuple(results))
    assert 1024 <= count <= 24000
    return tuple(replies)


def _compare(actual, expected):
    assert type(actual) is tuple and actual == expected
    for reply in actual:
        assert type(reply) is tuple
        for value in reply:
            _int(value)
    _size(actual)


def _hand_example():
    # The open direct section takes 12 seconds. Closing it requires the
    # other six sections, totalling 6,770 mm at 100 mm/s.
    requests = ((100, 0, 0, 1), (100, 1, 1, 0), (200, 0, 1, 7),
                (200, 0, 7, 1), (100, 0, 1, 7), (100, 1, 0, 7),
                (100, 8, 0, 7), (100, 0, 12, 12), (100, 0, 0, 1))
    items = tuple(_encode(*r) for r in requests)
    assert tuple(map(score, items)) == (1200, 6770, 1149, 1149, 2050, 850, 6990, 0, 1200)
    _compare(special(((), (((), items),))), ((3, 14, 3, 3, 5, 2, 14, 0, 3),))
    assert tuple(map(post, (0, 1, 499, 500, 501))) == (0, 1, 1, 1, 2)


def _distances(speed, closed):
    # Construct an undirected weighted graph without using the arc formulas.
    links = []
    for route in ((0, 1, 2, 3, 4, 5, 6, 0), (0, 7, 8, 9, 10, 11, 12, 0)):
        links.extend(zip(route, route[1:]))
    assert len(links) == len(_TRACK)
    d = [[0 if i == j else 10**9 for j in range(13)] for i in range(13)]
    for code, ((a, b), (length, cap)) in enumerate(zip(links, _TRACK), 1):
        if code != closed:
            whole, remainder = divmod(length * 100, min(speed, cap))
            d[a][b] = d[b][a] = whole + int(remainder != 0)
    for via in range(13):
        for start in range(13):
            for end in range(13):
                alt = d[start][via] + d[via][end]
                if alt < d[start][end]:
                    d[start][end] = alt
    return d


def _all_routes():
    for speed in (1, 100, 135, 136, 200, 260, 261, 2**51 - 1):
        frames = []
        expected = []
        for closed in range(15):
            d = _distances(speed, closed)
            items = tuple(_encode(speed, closed, i, j) for i in range(13) for j in range(13))
            times = tuple(t for row in d for t in row)
            assert tuple(map(score, items)) == times
            frames.append(((), items))
            expected.append(tuple(1 + (value - 1) // 500 for value in times))
        _compare(special(((), tuple(frames))), tuple(expected))


def main():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(x.isalnum() or x in " -" for x in name)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed) and label() == name
        for kind, payload in jobs.items():
            if previous is not None:
                assert previous[kind] != payload
            expected = _fresh(payload)
            actual = special(payload)
            _compare(actual, expected)
            saved.append((actual, expected))
            reverse = ((), tuple(((), items[::-1]) for _, items in reversed(payload[1])))
            _compare(special(reverse), tuple(row[::-1] for row in reversed(expected)))
            all_items = [i for _, items in payload[1] for i in items]
            cap = max(limit for _, limit in _TRACK)
            profiles = {min(i // 4096, cap) for i in all_items}
            routes = {tuple(sorted((i // 16 % 16, i % 16))) for i in all_items}
            print(seed, kind, "frames", len(payload[1]), "trips", len(all_items),
                  "unique requests", len(set(all_items)), "speed profiles", len(profiles),
                  "unordered stop pairs", len(routes))
        assert jobs == cases(seed)
        previous = jobs
    _hand_example()
    _all_routes()
    for actual, expected in saved:
        _compare(actual, expected)
    print("PASS all streams and 20280 graph comparisons")


if __name__ == "__main__":
    main()
