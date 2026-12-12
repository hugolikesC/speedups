"""Exact prefix sums and a trace of when it pays to build them."""

from itertools import accumulate

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from speedups import AdaptiveQuery


def range_sums(values):
    """Use a fixed snapshot and half-open windows. Count additions/subtractions."""
    values = tuple(values)

    def quote(window):
        a, b = window
        if not 0 <= a <= b <= len(values):
            raise ValueError("Window outside the snapshot")
        return b - a, 1

    def direct(window):
        a, b = window
        return sum(values[a:b])

    def build():
        return list(accumulate(values, initial=0))

    def prepared(prefix, window):
        a, b = window
        return prefix[b] - prefix[a]

    return AdaptiveQuery(direct, build, prepared, build_cost=len(values), quote=quote)


def trace():
    values = (3, -7, 0, 1, 20, -1, 5, 0, -3, 9)
    windows = [(0, 2), (8, 8), (2, 7), (0, 4), (1, 4), (0, 0), (0, 10), (0, 10)]
    engine = range_sums(values)
    print("step   width   answer    route     direct   eager   optimum   online")
    for a, b in windows:
        before = engine.costs.prepared_calls
        result = engine.query((a, b))
        c = engine.costs
        if result != sum(values[a:b]):
            raise AssertionError("Range sum disagrees with direct calculation")
        route = "prepared" if c.prepared_calls > before else "direct"
        if c.requests == c.built_at:
            route = "build"
        print(f"{c.requests:4d} {b-a:7d} {result:8d} {route:>9} "
              f"{c.direct:10d} {c.eager:7d} {c.optimum:9d} {c.online:8d}")


if __name__ == "__main__":
    trace()
