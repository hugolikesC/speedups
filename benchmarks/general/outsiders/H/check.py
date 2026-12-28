"""Run python3 -B check.py PATH_TO_TRUSTED_TRIAL.py."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _literal(order, fields):
    # Traverse the route once, recording the reading in every scenario.
    output = [bytearray(len(order)) for _ in fields]
    for j, cell in enumerate(order):
        for row, plane in zip(output, fields):
            row[j] = plane[cell]
    return tuple(bytes(row) for row in output)


def _verify(job, methods):
    assert type(job) is tuple and len(job) == 3
    op, order, fields = job
    assert type(op) is str and op == "picklist"
    assert type(order) is type(fields) is tuple
    assert all(type(field) is bytes for field in fields)
    width = len(fields[0]) if fields else 0
    assert all(len(field) == width for field in fields)
    assert all(type(pos) is int and 0 <= pos < width for pos in order)
    assert len(order)*len(fields) <= 100000
    before = repr(job)
    expected = _literal(order, fields)
    assert max(len(before), len(repr(expected))) < 2**20
    replies = []
    for method in methods:
        result = method(job)
        assert type(result) is tuple and all(type(x) is bytes for x in result)
        assert result == expected, (method.__name__, width, order[:24])
        assert before == repr(job)
        replies.append(result)
    return expected, replies


def _routes(jobs):
    assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
    _, sweep, fields = jobs["ordinary"]
    _, path, maps = jobs["adverse"]
    assert maps == fields and len(fields) == 24 and len(fields[0]) == 96*40
    assert len(sweep) == len(path) and len(set(sweep)) == len(sweep)
    assert set(path) <= set(sweep) and len(set(path)) < len(path)
    for route in (sweep, path):
        row, col = divmod(route[0], 96)
        for address in route[1:]:
            y, x = divmod(address, 96)
            assert abs(y-row) + abs(x-col) <= 1
            row, col = y, x


def _edges():
    yield "picklist", (), ()
    yield "picklist", (), (b"",)*4
    for n in range(6):
        for order in product(range(3), repeat=n):
            yield "picklist", order, (b"\0\x80\xff", b"xyz")
    for width in (1, 7, 8, 16, 255, 256, 257, 513, 2049):
        planes = tuple(bytes((i*17 + j*43 + i//11) % 256 for i in range(width))
                       for j in range(7))
        orders = ((), (width-1,), (0, width-1)*9, (0,)*32, tuple(range(width)),
                  tuple(range(width-1, -1, -1)), tuple(range(0, width, 3)),
                  tuple(reversed(range(0, width, 3))))
        for order in orders:
            yield "picklist", order, planes
        for n in (7, 8, 15, 16, 17):
            yield "picklist", tuple(i % width for i in range(n)), planes[:4]
    planes = tuple(bytes((i//256 + i*j) % 256 for i in range(4096)) for j in range(8))
    reverse = tuple(range(63, -1, -1))
    yield "picklist", reverse + reverse[::-1], planes
    yield "picklist", reverse + (1024, 1024, 0), planes
    yield "picklist", tuple(range(0, 4096, 256)), planes
    yield "picklist", tuple(range(3840, -1, -256)), planes
    yield "picklist", tuple(range(2000, 3000)) + (3800, 11), planes


def main(path):
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    target = _load("trusted_trial", path)
    app = _load("route_app", Path(__file__).with_name("workloads.py"))
    methods = (app.special, target.direct, target.strong, target.optimized)
    labels = app.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved, previous = [], {}
    for seed in (1, 2):
        jobs = app.cases(seed)
        _routes(jobs)
        for key, job in jobs.items():
            expected, replies = _verify(job, methods)
            if key in previous:
                earlier, readings = previous[key]
                assert earlier[1] != job[1] and earlier[2] != job[2] and readings != expected
            previous[key] = job, expected
            saved.append((expected, replies))
            print(seed, key, len(job[1]), "locations,", sum(map(len, expected)), "bytes")
        assert jobs == app.cases(seed)
    for count, job in enumerate(_edges(), 1):
        _verify(job, methods)
    assert all(reply == expected for expected, replies in saved for reply in replies)
    print(count, "edge jobs and all four generated jobs matched, including exact types.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
