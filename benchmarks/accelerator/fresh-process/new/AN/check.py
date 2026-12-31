"""Check the public generator contract and kitchen-specific limits."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


# At most four opening quarters, seven rush quarters and five closing quarters.
MAX_TICKETS = 4 * 6 + 7 * 18 + 5 * 5


def check_case(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    values, requests = result
    assert type(values) is tuple and len(values) == n
    assert type(requests) is tuple and len(requests) == q
    for value in values:
        assert type(value) is int and -(1 << 31) <= value < (1 << 31)
        # Even a single slot baking every pizza twice cannot take longer.
        assert 360 - 14 * 60 <= value <= MAX_TICKETS * 1200 - 10 * 60
    assert values[0] <= 1200 - 10 * 60
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n
        assert right - left <= 7 * MAX_TICKETS
        if n == 1:
            assert right == 1
    assert result == generate(seed, n, q)
    return result


def main():
    signals = set()
    schedules = set()
    widths = set()
    seeds = (1, 2, 17, 853)
    for seed in seeds:
        previous = ()
        for n, q in ((1, 0), (1, 4), (127, 30), (3000, 700)):
            values, requests = check_case(seed, n, q)
            assert values[:len(previous)] == previous
            previous = values
        assert generate(seed, 3000, 19) == (values, requests[:19])
        assert min(values) < 0 < max(values)
        signals.add(values)
        schedules.add(requests)
        widths.update(right - left for left, right in requests)
    assert len(signals) == len(schedules) == len(seeds)
    assert 0 in widths and 1 in widths and max(widths) > MAX_TICKETS
    for n, q in ((0, 1), (-1, 0), (1, -1)):
        try:
            generate(1, n, q)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    print("Checks passed")


if __name__ == "__main__":
    main()
