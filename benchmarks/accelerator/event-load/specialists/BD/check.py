"""Check the geometry of the ledger and the resulting exact desk histogram."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def independent(horizon, events):
    edges = {0, horizon}
    for a, b, _ in events:
        edges.update((a, b))
    points = sorted(edges)
    result = {}
    for left, right in zip(points, points[1:]):
        # Independently evaluate all records on one slot of this interval.
        load = sum(w for a, b, w in events if a <= left < b)
        assert load >= 0
        result[load] = result.get(load, 0) + right - left
    return tuple(sorted(result.items()))


def verify(horizon, events):
    complete = horizon // 32 * 32
    for a, b, _ in events:
        assert b <= (a // 160 + 1) * 160
        assert a > complete or a % 2 == 0
        assert b > complete or b % 2 == 0
    answer = solve(horizon, events)
    assert type(answer) is tuple and answer == independent(horizon, events)
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert sum(length for _, length in answer) == horizon
    assert sum(load*d for load, d in answer) == sum((b-a)*w for a, b, w in events)
    assert solve(horizon, events[::-1]) == answer
    return answer


def main(path):
    spec = spec_from_file_location("assigned_ledger", path)
    ledger = module_from_spec(spec)
    spec.loader.exec_module(ledger)
    # The half-day release begins at slot 14. The last five slots require
    # single-slot boundaries, with a complete release on the final two.
    records = ((0, 28, 5), (4, 12, 2), (0, 12, 1), (14, 28, -5),
               (33, 37, 4), (32, 34, 1), (35, 37, -4))
    assert verify(37, records) == ((0, 20), (1, 1), (4, 1), (5, 3), (6, 4), (8, 8))
    for i in range(390):
        n = i % 71
        sizes = (0, 1, 31, 32, 33, 159, 160, 161, 2*n, 2*n+1, 12*n, 12*n+1, 211)
        job = ledger.generate(541*i - 121, n, sizes[i % len(sizes)])
        assert verify(*job) == ledger.direct(*job)

    for seed in (None, -509, 18):
        for h in (10**12+7, 2**48-1, 10**15-31, 10**15):
            verify(*ledger.generate(seed, 137, h))
    # Force multiple projects in a single distant week and an incomplete
    # closing day. This also exercises repeated releases and idle gaps.
    _, clustered = ledger.generate(17, 113, 137)
    shift = 10**15 - 160
    distant = tuple((a+shift, b+shift, v) for a, b, v in clustered)
    verify(shift+137, distant)
    verify(10**15, ((0, 24, 6), (0, 24, -6), (4, 12, 2), (160, 192, 3)))


if __name__ == "__main__":
    main(sys.argv[1])
