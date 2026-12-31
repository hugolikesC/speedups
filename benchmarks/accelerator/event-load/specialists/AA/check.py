"""Compare bank-ordered processing with independent occupancy counts."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def reference(horizon, events):
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.add(a)
        cuts.add(b)
    ticks = sorted(cuts)
    histogram = {}
    for left, right in zip(ticks, ticks[1:]):
        busy = sum(w for a, b, w in events if a <= left < b)
        histogram[busy] = histogram.get(busy, 0) + (right - left)
    return tuple(sorted(histogram.items()))


def check_case(horizon, events):
    result = solve(horizon, events)
    assert type(result) is tuple
    assert all(type(pair) is tuple and len(pair) == 2
               and all(type(x) is int for x in pair) for pair in result)
    assert all(ticks > 0 for count, ticks in result)
    assert sum(ticks for count, ticks in result) == horizon
    assert sum(count * ticks for count, ticks in result) == sum(
        (b - a) * w for a, b, w in events)
    assert result == reference(horizon, events)
    return result


def check(workload):
    for seed in (-3, 0, 1, 2, 5, 77):
        for n in (0, 1, 2, 3, 4, 7, 15, 31, 63, 117):
            for horizon in (0, 1, 2, 7, 23, 48, 213):
                case = workload.generate(seed, n, horizon)
                result = check_case(*case)
                assert result == workload.direct(*case)
                assert all(0 <= load <= 7 for load, _ in result)

    for seed, n, h in ((3, 4, 10**15), (11, 56, 10**15 - 1),
                       (1, 152, 2**49 + 1), (87, 673, 2**47 - 5)):
        case = workload.generate(seed, n, h)
        expected = check_case(*case)
        assert solve(h, case[1][::-1]) == expected

    # Every bank hands off at tick 4. A vanished job changes nothing.
    handoff = ((0, 4, 4), (4, 4, 3), (4, 8, 4), (0, 4, 2), (4, 8, 2),
               (0, 4, 1), (4, 8, 1))
    assert check_case(10, handoff) == ((0, 2), (7, 8))
    assert check_case(10**15, ((5, 5, 4),)) == ((0, 10**15),)

    # The application has no negative jobs. Exercise the fallback with
    # cancellation, negative totals and a load beyond the bank capacity.
    adjustments = ((0, 12, 3), (2, 8, -3), (4, 7, -1), (6, 9, 12))
    check_case(12, adjustments)
    assert check_case(6, ((0, 4, 4), (1, 5, 5))) == ((0, 1), (4, 1), (5, 1), (9, 3))
    check_case(10**15, ((1, 10**15, -4), (2, 10**15 - 1, 4)))


if __name__ == "__main__":
    source, = sys.argv[1:]
    spec = importlib.util.spec_from_file_location("workload", source)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
