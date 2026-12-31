"""Independent literal checks and per-start circuit arithmetic."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("metering", path)
    assert spec is not None and spec.loader is not None
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def single_route(nxt, start):
    # Trace this one start in isolation. No shared slots or join offsets.
    seen = {}
    stops = []
    x = start
    while x not in seen:
        seen[x] = len(stops)
        stops.append(x)
        x = nxt[x]
    entry = seen[x]
    assert entry <= 20 and len(stops) <= 279
    return stops[:entry], stops[entry:]


def independent(nxt, cost, start, steps):
    street, circuit = single_route(nxt, start)
    if steps < len(street):
        return street[steps], sum(cost[x] for x in street[:steps])
    laps, rest = divmod(steps - len(street), len(circuit))
    initial = sum(cost[x] for x in street)
    full = sum(cost[x] for x in circuit)
    final = sum(cost[x] for x in circuit[:rest])
    return circuit[rest], initial + laps * full + final


def verify(data, expected):
    actual = solve(*data)
    assert type(actual) is tuple and len(actual) == len(expected)
    for query, answer, reference in zip(data[2], actual, expected):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is type(answer[1]) is int
        assert answer == reference, (query, answer, reference)


def check_small(app):
    count = 0
    for seed in (None, -99, 0, 3, 11, 94):
        for n, m in ((1, 9), (2, 3), (15, 16), (24, 12), (75, 54), (190, 29),
                     (287, 7), (778, 21), (1101, 4)):
            verify(app.generate(seed, n, 0, 71), ())
            for horizon in (0, 1, 7, 19, 20, 39, 301):
                data = app.generate(seed, n, m, horizon)
                expected = app.direct(*data)
                verify(data, expected)
                count += 1
    assert count == 378


def check_joins(app):
    # Use an interior street stop first. Later requests start upstream
    # and reach that stop before the regular circuit is due to begin.
    for seed in range(32):
        nxt, cost, _ = app.generate(seed, 1009, 0, 0)
        heads = sorted(set(range(len(nxt))) - set(nxt))
        for head in heads:
            street, circuit = single_route(nxt, head)
            d = len(street)
            if d != 20:
                continue
            # A dense batch ensures even short walks use the shared paths.
            queries = ((street[-2], 21), (street[1], 10), (head, 10),
                       (head, d - 1), (head, d), (head, d + 1),
                       (circuit[-1], 19), (head, 10)) * 32
            data = nxt, cost, queries
            verify(data, app.direct(*data))
            longer = ((circuit[-1], 593), (head, 592), (street[1], 592),
                      (circuit[0], 590), (head, 592))
            data = nxt, cost, longer
            verify(data, app.direct(*data))
            return
    raise AssertionError("no long verification street in test maps")


def check_long(app):
    for seed, n, m in ((17, 1, 5), (39, 83, 97), (503, 267, 211),
                       (81, 1207, 53), (-31, 5600, 2), (2, 5600, 1)):
        for horizon in (10**12 + 73, 10**15 - 3, 10**15):
            data = app.generate(seed, n, m, horizon)
            nxt, cost, queries = data
            expected = tuple(independent(nxt, cost, x, k) for x, k in queries)
            verify(data, expected)


if __name__ == "__main__":
    application = load_application(sys.argv[1])
    check_small(application)
    check_joins(application)
    check_long(application)
