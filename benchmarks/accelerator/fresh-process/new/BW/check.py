"""Check graph geometry, itinerary boundaries and reproducibility."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_case(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    graph, requests = result
    assert type(graph) is tuple and len(graph) == n
    assert type(requests) is tuple and len(requests) == q
    assert result == generate(seed, n, q)
    assert sum(map(len, graph)) <= 6 * n

    previous_bridge = None
    one_way = False
    for post, row in enumerate(graph):
        assert type(row) is tuple and len(row) <= 3
        for other in row:
            assert type(other) is int and 0 <= other < n
            assert row.count(other) == 1
            if other == (post ^ 1):
                assert post in graph[other]
                if post % 2 == 0:
                    if previous_bridge is None:
                        assert post == 0
                    else:
                        assert 4 <= (post - previous_bridge) // 2 <= 13
                    previous_bridge = post
            else:
                assert abs(post - other) == 2
                if post not in graph[other]:
                    one_way = True
    if n == 1:
        assert graph == ((),) and requests == ((0, 0),) * q
    else:
        assert previous_bridge is not None
        assert (n - 2 - previous_bridge) // 2 < 13
    if n >= 3000:
        assert one_way

    # A break between consecutive legs can occur only at bridge entrances.
    previous = None
    for leg in requests:
        assert type(leg) is tuple and len(leg) == 2
        start, stop = leg
        assert type(start) is int and 0 <= start < n
        assert type(stop) is int and 0 <= stop < n
        if n > 1 and start != previous:
            assert (start ^ 1) in graph[start]
            if previous is not None:
                assert (previous ^ 1) in graph[previous]
        previous = stop


def main():
    for seed in (1, 17, 404):
        for n, q in ((1, 0), (1, 4), (2, 3), (3, 7), (127, 30),
                     (3000, 700), (8192, 8192)):
            check_case(seed, n, q)
    graph, legs = generate(17, 127, 30)
    other_graph, other_legs = generate(404, 127, 30)
    assert graph != other_graph and legs != other_legs
    assert generate(17, 127, 13) == (graph, legs[:13])
    for n, q in ((0, 0), (1, -1), (8193, 1), (1, 8193)):
        try:
            generate(1, n, q)
        except ValueError:
            continue
        raise AssertionError("Out-of-bounds arguments accepted")
    print("OK")


if __name__ == "__main__":
    main()
