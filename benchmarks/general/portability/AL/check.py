"""Run python3 -B check.py with CPython 3.10 or later."""

from workload import cases, project, special


def verify(rows, requests):
    # Independent forward lookup, including the order of repeated requests.
    expected = tuple(next((i for i, (room, _, _) in enumerate(rows)
                           if room == wanted), -1) for wanted in requests)
    result = special(rows, requests)
    assert type(result) is tuple and all(type(i) is int for i in result)
    assert result == expected
    for row in rows:
        key = project(row)
        assert type(key) is int and key == row[0]
    return result


def main():
    saved = []
    prior = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        assert jobs["ordinary"][0] == jobs["adverse"][0]
        for kind, payload in jobs.items():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert type(rows) is tuple and type(requests) is tuple
            assert 256 <= len(rows) <= 2048 and len(requests) == 48
            assert len(rows) * len(requests) <= 120000
            assert all(type(k) is int and 0 < k < 2**30 for k in requests)
            assert len(set(requests)) == (6 if kind == "ordinary" else 48)
            assert rows == tuple(sorted(rows, key=lambda r: (r[1], r[0])))
            last = {}
            for row in rows:
                assert type(row) is tuple and len(row) == 3
                assert all(type(v) is int and 0 < v < 2**30 for v in row)
                room, start, stop = row
                assert 480 <= start < stop <= 1080
                assert start % 30 == stop % 30 == 0
                assert room not in last or last[room] < start
                last[room] = stop
            assert len(last) == 368 < len(rows)
            if prior:
                assert rows != prior[kind][0] and requests != prior[kind][1]
            answer = verify(rows, requests)
            assert -1 in answer and any(i >= 0 for i in answer)
            saved.append((payload, answer))
            print(seed, kind, len(rows), "openings,", answer.count(-1), "misses")
        prior = jobs

    feed = ((205, 480, 510), (601, 480, 540), (205, 600, 660), (404, 930, 990))
    assert verify(feed, (205, 404, 800, 601, 205)) == (0, 3, -1, 1, 0)
    assert verify(feed, (0, 2, 480)) == (-1, -1, -1)
    assert verify((), (205,)) == (-1,)
    assert verify(feed, ()) == ()
    for payload, answer in reversed(saved):
        assert special(*payload) == answer
    print("PASS")


if __name__ == "__main__":
    main()
